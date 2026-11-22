#pragma once
#include "lvgl_theme.h"
#include "esp_log.h"
#include <string>
#ifdef FACES_V26_ADAPTER
#include "esp_timer.h"
#include <memory>

struct DynamicGlyphCache {};
using esp_pm_lock_handle_t = void*;
constexpr int ESP_PM_APB_FREQ_MAX = 0;
inline esp_err_t esp_pm_lock_create(int, int, const char*, esp_pm_lock_handle_t*) {
    return ESP_ERR_NOT_SUPPORTED;
}
inline esp_err_t esp_pm_lock_delete(esp_pm_lock_handle_t) { return ESP_OK; }
#endif
class Display {
protected:
    int width_ = 0, height_ = 0;
    bool setup_ui_called_ = false;
    Theme* current_theme_ = nullptr;
    friend class DisplayLockGuard;
    virtual bool Lock(int = 0) = 0;
    virtual void Unlock() = 0;
public:
    virtual ~Display() = default;
    virtual void SetupUI() { setup_ui_called_ = true; }
    virtual void SetChatMessage(const char*, const char*) {}
    virtual void RemoveChatMessage(const char*, const char*) {}
    virtual bool SetEmotion(const char*) { return false; }
    virtual void SetTheme(Theme*) {}
    virtual bool IsMonochrome() const { return false; }
};
class DisplayLockGuard {
    Display* display_;
    bool locked_;
public:
    explicit DisplayLockGuard(Display* display) : display_(display), locked_(display->Lock(30000)) {}
    ~DisplayLockGuard() { if (locked_) display_->Unlock(); }
    explicit operator bool() const { return locked_; }
};
class LvglDisplay : public Display {
protected:
    lv_display_t* display_ = nullptr;
    lv_obj_t *network_label_ = nullptr, *status_label_ = nullptr, *notification_label_ = nullptr;
    lv_obj_t *mute_label_ = nullptr, *battery_label_ = nullptr;
    lv_obj_t *low_battery_popup_ = nullptr, *low_battery_label_ = nullptr;
#ifdef FACES_V26_ADAPTER
    esp_timer_handle_t notification_timer_ = nullptr;
    esp_pm_lock_handle_t pm_lock_ = nullptr;
    std::unique_ptr<DynamicGlyphCache> dynamic_glyph_cache_;
#endif
public:
#ifdef FACES_V26_ADAPTER
    LvglDisplay();
    ~LvglDisplay() override;
    void ShowNotification(const char* notification, int duration_ms = 3000);
    virtual void SetPowerSaveMode(bool on);
#else
    virtual void SetPowerSaveMode(bool) {}
#endif
    lv_display_t* TestDisplay() { return display_; }
    void TestSetStatus(const char* text) { lv_label_set_text(status_label_, text); }
};
