#include <algorithm>
#include <charconv>
#include <cmath>
#include <iterator>
#include <numbers>
#include <string_view>

namespace Components::ScoutReports
{
  struct Dot
  {
    int x, y, angle, until;
  };

  struct Sweep
  {
    int time, north, centered, x, y, count;
    Dot marks[18]; // One sample per player slot in a standard IW4 lobby.
  };

  struct Compass
  {
    float x, y, degrees;
    float width, height, range;
  };

  struct Stamp
  {
    float x, y, angle, alpha;
  };

  // A malformed or truncated message must not put a partial sweep on
  // screen. Nothing in this packet refers to a local entity or player.
  static bool decode(std::string_view input, Sweep& sweep)
  {
    const auto number = [&input](int& value, int lo, int hi)
    {
      if (input.empty()) return false;
      const auto* end = input.data() + input.size();
      const auto result = std::from_chars(input.data(), end, value);
      if (result.ec != std::errc{} || value < lo || value > hi) return false;
      if (result.ptr == end)
        input = {};
      else
      {
        if (*result.ptr != ',' || result.ptr + 1 == end) return false;
        input.remove_prefix(static_cast<std::size_t>(result.ptr - input.data()) + 1);
      }
      return true;
    };
    constexpr int extent = 131072;
    if (input.size() > 1023 || !number(sweep.time, 0, 2147483647) ||
        !number(sweep.north, -36000, 36000) || !number(sweep.centered, 0, 1) ||
        !number(sweep.x, -extent, extent) || !number(sweep.y, -extent, extent)) return false;
    sweep.count = 0;
    while (!input.empty())
    {
      if (sweep.count == static_cast<int>(std::size(sweep.marks))) return false;
      auto& p = sweep.marks[sweep.count++];
      if (!number(p.x, -extent, extent) || !number(p.y, -extent, extent) ||
          !number(p.angle, -1, 359) || !number(p.until, 1, 5000)) return false;
    }
    return sweep.count > 0;
  }

  static bool project(const Compass& plane, const Dot& point, int age, float radius, Stamp& output)
  {
    if (age < 0 || age >= point.until || !std::isfinite(plane.range) || !(plane.range > 0) ||
        !std::isfinite(plane.width) || !std::isfinite(plane.height) ||
        !(plane.width > 2 * radius) || !(plane.height > 2 * radius)) return false;
    const float yaw = plane.degrees * std::numbers::pi_v<float> / 180.f;
    const float cosine = std::cos(yaw), sine = std::sin(yaw);
    const float x = static_cast<float>(point.x) - plane.x;
    const float y = static_cast<float>(point.y) - plane.y;
    const float scale = plane.width / plane.range;
    const float right = (x * sine - y * cosine) * scale;
    const float down = -(x * cosine + y * sine) * scale;
    if (!std::isfinite(right) || !std::isfinite(down)) return false;

    // Scale both coordinates by the same amount at a border so the
    // direction stays true even at a corner or with a rectangular map.
    const float divisor = std::max({1.f, std::abs(right) / (.5f * plane.width - radius),
                                       std::abs(down) / (.5f * plane.height - radius)});
    output.x = .5f * plane.width + right / divisor;
    output.y = .5f * plane.height + down / divisor;
    output.angle = point.angle < 0 ? 0.f : plane.degrees - static_cast<float>(point.angle);
    output.alpha = std::min(1.f, static_cast<float>(point.until - age) / 300.f);
    return true;
  }
}
