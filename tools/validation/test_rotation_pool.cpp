// Standalone C++20 checks. Synthetic identifiers never go to the server.
#include "../rotation_pool.inc"

#include <cassert>
#include <iostream>

using namespace Components::MatchPool;

const std::string ticket = "1234567890abcdef1234567890abcdef";

std::string header(std::size_t n)
{
  return "BWP1 " + ticket + " " + std::to_string(n) + "\n";
}

std::string fixture(std::size_t n, bool mixed)
{
  std::ostringstream data;
  data << header(n);
  for (std::size_t i = 0; i < n; ++i)
    data << "mp_demo" << i << (i % 3 ? " stock war " : " port war ")
         << (mixed && i % 4 == 0 ? "war" : "war dm sd koth oneflag arena sab gtnw dom dd ctf") << "\r\n";
  return data.str();
}

void reject(const std::string& data)
{
  std::istringstream input(data);
  try
  {
    (void) readPlan(input, ticket);
    assert(false);
  }
  catch (const std::runtime_error&) {}
}

void simulate(std::size_t n, bool mixed, unsigned seed)
{
  std::istringstream input(fixture(n, mixed));
  Pool pool(readPlan(input, ticket), seed);
  assert(pool.entries().size() == n && pool.choices().size() == 1);
  std::size_t lastId = n;
  std::string mode;
  std::unordered_set<std::size_t> reached;
  std::unordered_map<std::string, std::size_t> uses;
  std::vector<std::string> personal(n);
  for (std::size_t step = 0; step < 3*n; ++step)
  {
    const auto set = pool.choices();
    const auto index = step == 0 || step % 3 == 0 ? 0u : pool.available() == 1 ? 2u : step % 3;
    const auto choose = index == 0 || n <= 2 ? std::string{} : pool.card(set[index]);
    const auto next = pool.take(choose);
    const auto& row = pool.entries()[next.id];
    assert(row.port == (next.id % 3 == 0));
    assert(std::ranges::find(row.modes, next.mode) != row.modes.end());
    assert(next.id == set[n > 2 ? index : 0].id);
    assert(n == 1 || lastId != next.id);
    assert(row.modes.size() == 1 || (mode != next.mode && personal[next.id] != next.mode));
    mode = personal[next.id] = next.mode;
    ++uses[mode];
    lastId = next.id;
    assert(pool.played() == step + 1);
    assert(pool.choices().size() == (n > 2 ? 3 : 1));
    for (const auto& c : pool.choices())
    {
      assert(c.id < n && (c.id != lastId || n == 1));
      assert(pool.offer(next).size() < 256);
      const auto& e = pool.entries()[c.id];
      assert(e.modes.size() == 1 || mode != c.mode);
    }
    if (n > 2)
    {
      const auto& ballot = pool.choices();
      assert(ballot[0].id != ballot[1].id);
      if (pool.available() >= 4)
      {
        assert(ballot[2].id != ballot[0].id && ballot[2].id != ballot[1].id);
        if (!mixed) assert(ballot[0].mode != ballot[1].mode && ballot[2].mode != ballot[0].mode && ballot[2].mode != ballot[1].mode);
      }
    }
    reached.insert(next.id);
    if ((step + 1) % n == 0)
    {
      assert(reached.size() == n);
      reached.clear();
    }
  }
  if (!mixed && n >= 85)
  {
    assert(uses.size() == 11);
    for (const auto& [key, count] : uses) assert(count >= 3 * n / 11 - 3 && count <= 3 * n / 11 + 4);
  }
  assert(pool.cycle() == 4);
}

int main()
{
  const std::string line = "mp_rust stock sd war sd\n";
  for (const auto& row : {"mp_a stock sd war", "mp_a stock foo foo", "mp_ stock war war",
                           "mp_a stock sd sd sd", "mp_demo;map stock war war", "mp_x wrong war war",
                           "mp_x port war war\nmp_rust port dm dm", "mp_a port sd sd\n\n"})
    reject(header(1) + row);
  reject(header(2) + line + line);
  reject(header(300) + line);
  reject("BWP1 " + ticket + " 1 junk\n" + line);
  reject("BWP1 00000000000000000000000000000000 1\n" + line);
  reject(header(0));
  for (unsigned n : {1u, 2u, 3u, 4u, 26u, 40u, 85u, 150u, 300u, 1001u})
  {
    for (unsigned seed = 0; seed < 4; ++seed)
    {
      simulate(n, false, seed);
      simulate(n, true, seed);
    }
    // A yes vote on the second card at the one-map boundary is
    // respected. A pending map must remain available, even there.
    if (n > 2)
    {
      std::istringstream input(fixture(n, false));
      Pool pool(readPlan(input, ticket), 99u);
      for (unsigned i = 0; i < n-1; ++i) assert(pool.take("").id == i);
      const auto alt = pool.choices()[1];
      assert(alt.id != n-1 && alt.id != n-2);
      assert(pool.take(pool.card(alt)).id == alt.id);
      assert(pool.take("mp_rogue port war").id == n-1);
    }
    std::cout << n << " entries, 24 simulated cycles passed\n";
  }
}
