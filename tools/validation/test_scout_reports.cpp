// Standalone test for the exact parser and projection used by the HUD.
#include <cassert>
#include <iostream>
#include <string>

#include "../scout_reports.inc"

int main()
{
  using namespace Components::ScoutReports;
  Sweep sweep{};
  const std::string header = "51200,9000,1,1183,-650";
  assert(decode(header + ",1504,1539,-1,5000,1062,1101,0,1300", sweep));
  assert(sweep.count == 2 && sweep.time == 51200 && sweep.centered);
  assert(sweep.marks[0].angle == -1 && sweep.marks[1].angle == 0);
  assert(sweep.marks[0].until == 5000 && sweep.marks[1].until == 1300);
  std::string crowded = header;
  for (int i = 0; i < 17; ++i) crowded += ",-131072,131072,359,5000";
  assert(decode(crowded, sweep) && sweep.count == 17);
  for (const auto* suffix : {"", ",", ",2,3", ",2,3,4,", ",2,3,360,40", ",2,3,-2,40",
                            ",2,3,4,0", ",2,3,4,5001", ",1,2,3,4,", ",1,2,3,4,a",
                            ",1x,3,4,100", ",2147483648,1,2,3", ",131073,1,2,3"})
    assert(!decode(header + suffix, sweep));
  assert(!decode("0", sweep));
  assert(!decode("2,,1,40,4,5,6,7,9", sweep));
  assert(!decode(crowded + ",1,2,-1,10,3,4,-1,30", sweep));
  assert(!decode(std::string(1100, '0'), sweep));

  Compass plane{1504.f, 1101.f, 90.f, 100.f, 100.f, 1400.f};
  const auto near = [](float a, float b) { return std::abs(a - b) < .001f; };
  Stamp mark{};
  const Dot north{1504, 1521, 180, 1300};
  assert(project(plane, north, 0, 7.f, mark));
  assert(near(mark.x, 50.f) && near(mark.y, 20.f) && near(mark.angle, -90.f));
  assert(mark.alpha == 1.f);
  assert(!project(plane, north, -1, 7.f, mark));
  assert(!project(plane, north, 1300, 7.f, mark));
  assert(project(plane, north, 1150, 7.f, mark) && near(mark.alpha, .5f));
  plane.degrees = 0.f;
  assert(project(plane, north, 100, 7.f, mark));
  assert(near(mark.x, 20.f) && near(mark.y, 50.f) && near(mark.angle, -180.f));
  plane.degrees = 270.f;
  assert(project(plane, north, 100, 7.f, mark));
  assert(near(mark.x, 50.f) && near(mark.y, 80.f) && near(mark.angle, 90.f));
  plane = {0, 0, 90.f, 200.f, 100.f, 1400.f};
  assert(project(plane, {7000, 7000, -1, 1000}, 100, 6.f, mark));
  assert(near(mark.x, 144.f) && near(mark.y, 6.f) && mark.angle == 0.f);
  for (int yaw = 0; yaw < 360; ++yaw)
  {
    plane.degrees = static_cast<float>(yaw);
    assert(project(plane, {7800, -3020, 65, 1300}, 150, 6.f, mark));
    assert(mark.x >= 5.999f && mark.x <= 194.001f);
    assert(mark.y >= 5.999f && mark.y <= 94.001f);
    assert(near(mark.angle, plane.degrees - 65.f));
  }
  plane.range = 0.f;
  assert(!project(plane, north, 100, 7.f, mark));
  std::cout << "Scout reports, expiry and all 360 compass headings passed.\n";
}
