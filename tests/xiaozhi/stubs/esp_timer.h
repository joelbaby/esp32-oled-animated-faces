#pragma once
#include "esp_err.h"
#include "esp_lvgl_port.h"
#include <condition_variable>
#include <future>
#include <mutex>

enum esp_timer_dispatch_t { ESP_TIMER_TASK };
struct esp_timer_create_args_t {
    void (*callback)(void*);
    void* arg;
    esp_timer_dispatch_t dispatch_method;
    const char* name;
    bool skip_unhandled_events;
};

struct HostTimer {
    esp_timer_create_args_t config;
    std::mutex mutex;
    std::condition_variable state_changed;
    bool armed = false;
    bool callback_running = false;
    explicit HostTimer(const esp_timer_create_args_t& args) : config(args) {}
};
using esp_timer_handle_t = HostTimer*;

namespace fake_timer {
inline esp_timer_handle_t notification = nullptr;

inline void RunNotification(esp_timer_handle_t timer, std::shared_future<void> run_callback) {
    {
        std::lock_guard lock(timer->mutex);
        assert(timer->armed);
        timer->armed = false;
        timer->callback_running = true;
        timer->state_changed.notify_all();
    }
    run_callback.wait();
    timer->config.callback(timer->config.arg);
    std::lock_guard lock(timer->mutex);
    timer->callback_running = false;
    timer->state_changed.notify_all();
}

inline void WaitForCallback(esp_timer_handle_t timer) {
    std::unique_lock lock(timer->mutex);
    timer->state_changed.wait(lock, [timer] { return timer->callback_running; });
}
}

inline esp_err_t esp_timer_create(const esp_timer_create_args_t* args, esp_timer_handle_t* timer) {
    assert(!fake_timer::notification);
    fake_timer::notification = *timer = new HostTimer(*args);
    return ESP_OK;
}

inline esp_err_t esp_timer_start_once(esp_timer_handle_t timer, uint64_t) {
    std::lock_guard lock(timer->mutex);
    timer->armed = true;
    return ESP_OK;
}

inline esp_err_t esp_timer_stop(esp_timer_handle_t timer) {
    std::lock_guard lock(timer->mutex);
    timer->armed = false;
    return ESP_OK;
}

inline esp_err_t esp_timer_stop_blocking(esp_timer_handle_t timer, uint32_t) {
    assert(fake_port::depth == 0);
    std::unique_lock lock(timer->mutex);
    timer->armed = false;
    timer->state_changed.wait(lock, [timer] { return !timer->callback_running; });
    return ESP_OK;
}

inline esp_err_t esp_timer_delete(esp_timer_handle_t timer) {
    {
        std::lock_guard lock(timer->mutex);
        assert(!timer->armed && !timer->callback_running);
    }
    assert(fake_timer::notification == timer);
    fake_timer::notification = nullptr;
    delete timer;
    return ESP_OK;
}
