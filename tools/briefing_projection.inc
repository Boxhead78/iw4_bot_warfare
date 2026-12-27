// Anamorphic and square-pixel camera frames share a single optical space.
// The two local game cameras cover up to 43:18 and 32:9 respectively.
namespace Components::IntermissionArt
{
  namespace
  {
    struct Header
    {
      char magic[8];
      unsigned width, height, numerator, denominator, length, checksum;
    };
    static_assert(sizeof(Header)==32);

    struct Window
    {
      unsigned x, y, width, height;
    };

    bool wideCamera(double screen)
    {
      return screen > (43. / 18. + 1.e-5);
    }

    // Work in optical coordinates, then address the source raster. At any
    // narrower aspect only peripheral scenery falls outside the viewport.
    Window compose(const Header& info, double screen)
    {
      const auto lens = static_cast<double>(info.numerator) / info.denominator;
      const auto width = static_cast<unsigned>(std::max(1.0, std::round(info.width * std::min(1.0, screen/lens))));
      const auto height = static_cast<unsigned>(std::max(1.0, std::round(info.height * std::min(1.0, lens/screen))));
      return { (info.width-width)/2, (info.height-height)/2, width, height };
    }
  }
}
