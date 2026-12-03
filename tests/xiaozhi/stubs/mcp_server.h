#pragma once
#include <functional>
#include <map>
#include <string>
#include <vector>
#include <stdexcept>
using ReturnValue = bool;
enum PropertyType { kPropertyTypeString };
class Property {
public:
    std::string name;
    std::string text;
    Property(const char* n, PropertyType) : name(n) {}
    template<class T> T value() const { return text; }
};
class PropertyList {
    std::vector<Property> values_;
public:
    PropertyList(std::initializer_list<Property> values) : values_(values) {}
    const Property& operator[](const std::string& key) const {
        for (const auto& p : values_) if (p.name == key) return p;
        throw std::runtime_error("missing property");
    }
    void Set(const std::string& value) { values_.front().text = value; }
};
class McpServer {
    std::map<std::string,std::function<ReturnValue(const PropertyList&)>> tools_;
public:
    unsigned registrations = 0;
    static McpServer& GetInstance() { static McpServer server; return server; }
    void AddTool(const char* name, const char*, PropertyList,
                 std::function<ReturnValue(const PropertyList&)> call) {
        tools_[name] = std::move(call); ++registrations;
    }
    bool Invoke(const char* name, const char* expression) {
        PropertyList p({Property("expression",kPropertyTypeString)});
        p.Set(expression); return tools_.at(name)(p);
    }
};
