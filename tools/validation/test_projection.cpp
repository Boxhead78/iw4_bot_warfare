// Standalone check with no renderer, game files or GPU dependencies.
// cl /std:c++20 /EHsc /permissive- /W4 /WX test_projection.cpp
#include <algorithm>
#include <cassert>
#include <cmath>
#include <iostream>

#include "../briefing_projection.inc"

int main()
{
  using namespace Components::IntermissionArt;
  constexpr Header standard{"", 3440, 1440, 3440, 1440, 0, 0};
  constexpr Header panoramic{"", 3440, 1440, 32, 9, 0, 0};
  const auto full = compose(standard, 3440. / 1440.);
  assert(full.width == 3440 && full.height == 1440 && full.x == 0 && full.y == 0);
  const auto tv = compose(standard, 16. / 9.);
  assert(tv.width == 2560 && tv.height == 1440 && tv.x == 440 && tv.y == 0);
  const auto classic = compose(standard, 4. / 3.);
  assert(classic.width == 1920 && classic.height == 1440 && classic.x == 760 && classic.y == 0);
  assert(!wideCamera(3440. / 1440.) && wideCamera(3840. / 1600.));
  const auto two = compose(panoramic, 5120. / 1440.);
  assert(two.width == 3440 && two.height == 1440 && two.x == 0 && two.y == 0);

  unsigned count=0;
  for (const int height : {480, 600, 720, 768, 800, 900, 1024, 1050, 1080, 1200, 1440, 1600, 2160, 4320})
  {
    for (int width = 320; width <= 8192; ++width)
    {
      const auto ratio = static_cast<double>(width)/height;
      const auto& frame = wideCamera(ratio) ? panoramic : standard;
      const auto view = compose(frame, ratio);
      assert(view.width && view.height);
      assert(view.x + view.width <= frame.width && view.y + view.height <= frame.height);
      assert(frame.width - (2*view.x + view.width) <= 1);
      assert(frame.height - (2*view.y + view.height) <= 1);
      if (ratio <= 32. / 9.) assert(view.y == 0 && view.height == frame.height);
      const auto optics = static_cast<double>(frame.numerator)/frame.denominator;
      const double raster = optics * frame.height / frame.width;
      const auto shown = raster * view.width / view.height;
      // Either axis may be rounded to the closest actual source pixel.
      assert(std::abs(shown - ratio) * view.height <= std::max(raster, ratio) * .500001);
      ++count;
    }
  }
  std::cout << count << " projections passed\n";
}
