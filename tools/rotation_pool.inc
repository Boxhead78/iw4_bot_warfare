// Process-local, validated map pool. The engine executes a single native
// gametype/map pair per transition. Only three offers cross the script boundary.
#include <algorithm>
#include <array>
#include <cstddef>
#include <fstream>
#include <numeric>
#include <random>
#include <sstream>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <vector>

namespace Components::MatchPool
{
  struct Entry
  {
    std::string map;
    bool port{};
    std::string preferred;
    std::vector<std::string> modes;
  };

  struct Choice
  {
    std::size_t id;
    std::string mode;
  };

  inline bool sessionId(const std::string& value)
  {
    return value.size() == 32 && value.find_first_not_of("0123456789abcdef") == std::string::npos;
  }

  inline std::vector<Entry> readPlan(std::istream& source, const std::string& session)
  {
    static const std::unordered_set<std::string> known{
      "war", "dm", "dom", "koth", "sab", "sd", "dd", "arena", "oneflag", "ctf", "gtnw"
    };
    std::string line, signature, id, extra;
    std::size_t count{};
    std::getline(source, line);
    std::istringstream first(line);
    if (!sessionId(session) || !(first >> signature >> id >> count) || signature != "BWP1" ||
        id != session || !count || first >> extra)
      throw std::runtime_error("Missing or stale rotation header");
    std::unordered_set<std::string> names;
    std::vector<Entry> result;
    while (std::getline(source, line))
    {
      Entry entry;
      std::istringstream row(line);
      std::string kind;
      if (!(row >> entry.map >> kind >> entry.preferred) || !entry.map.starts_with("mp_") ||
          entry.map.size() < 4 || entry.map.size() > 40 ||
          entry.map.find_first_not_of("abcdefghijklmnopqrstuvwxyz_0123456789") != std::string::npos ||
          (kind != "port" && kind != "stock") || !names.insert(entry.map).second)
        throw std::runtime_error("Invalid or duplicate map on line " + std::to_string(result.size() + 2));
      entry.port = kind == "port";
      std::string mode;
      while (row >> mode)
      {
        if (!known.contains(mode) || std::ranges::find(entry.modes, mode) != entry.modes.end())
          throw std::runtime_error("Unknown or duplicate mode for " + entry.map);
        entry.modes.push_back(mode);
      }
      if (std::ranges::find(entry.modes, entry.preferred) == entry.modes.end())
        throw std::runtime_error("Missing or ineligible preferred mode for " + entry.map);
      result.push_back(std::move(entry));
    }
    if (source.bad() || !source.eof() || result.size() != count)
      throw std::runtime_error("Incomplete rotation: expected " + std::to_string(count) +
                               " maps, read " + std::to_string(result.size()));
    return result;
  }

  class Pool
  {
  public:
    Pool(std::vector<Entry> rows, unsigned seed)
      : entries_(std::move(rows)), random_(seed), last_(entries_.size()), when_(entries_.size())
    {
      if (entries_.empty()) throw std::runtime_error("Empty map pool");
      rest_.resize(entries_.size());
      std::iota(rest_.begin(), rest_.end(), std::size_t{});
      choices_.push_back({0, entries_.front().preferred});
    }

    const std::vector<Entry>& entries() const { return entries_; }
    const std::vector<Choice>& choices() const { return choices_; }
    std::size_t available() const { return rest_.size(); }
    std::size_t cycle() const { return cycle_; }
    std::size_t played() const { return clock_; }

    std::string card(const Choice& target) const
    {
      const auto& e = entries_.at(target.id);
      return e.map + " " + target.mode + (e.port ? " port" : " stock");
    }

    std::string offer(const Choice& current) const
    {
      std::string text = card(current);
      for (const auto& choice : choices_) text += " " + card(choice);
      return text;
    }

    // Only the server script can request an exact offer. Text from dvars
    // never goes to the command interpreter, even when a card is stale.
    Choice take(const std::string& request)
    {
      const auto match = std::ranges::find_if(choices_, [&](const auto& c) { return card(c) == request; });
      const Choice next = match != choices_.end() ? *match : choices_.front();
      const auto pos = std::ranges::find(rest_, next.id);
      if (pos == rest_.end())
      {
        // With one unplayed map the second visible card is a deliberate
        // alternative from the oldest quarter. Keep the unplayed map first.
        if (rest_.size() != 1) throw std::logic_error("Stale rotation");
        refill(next.id, rest_.front());
      }
      else
      {
        rest_.erase(pos);
        if (match != choices_.end() && rest_.size() > 1)
        {
          // A passed-over card goes to the back, never into the played set.
          for (std::size_t i = 0; i < (std::min)(choices_.size(), std::size_t{2}); ++i)
          {
            const auto cardId = choices_[i].id;
            if (cardId != next.id)
            {
              const auto other = std::ranges::find(rest_, cardId);
              if (other != rest_.end()) std::rotate(other, other + 1, rest_.end());
            }
          }
        }
        if (rest_.empty()) refill(next.id, next.id);
      }
      last_[next.id] = next.mode;
      when_[next.id] = ++clock_;
      ++frequency_[next.mode];
      propose(next);
      return next;
    }

  private:
    std::vector<Entry> entries_;
    std::mt19937 random_;
    std::vector<std::string> last_;
    std::vector<std::size_t> when_;
    std::unordered_map<std::string, std::size_t> frequency_;
    std::vector<std::size_t> rest_;
    std::vector<Choice> choices_;
    std::size_t clock_{}, cycle_{1};

    std::size_t draw(std::size_t low, std::size_t high)
    {
      return std::uniform_int_distribution<std::size_t>(low, high)(random_);
    }

    void refill(std::size_t current, std::size_t carry)
    {
      ++cycle_;
      rest_.resize(entries_.size());
      std::iota(rest_.begin(), rest_.end(), std::size_t{});
      std::ranges::shuffle(rest_, random_);
      // The last map is never a candidate for an immediate return.
      if (rest_.size() > 1)
      {
        auto recent = std::ranges::find(rest_, current);
        if (carry != current) rest_.erase(recent);
        else std::iter_swap(recent, rest_.end() - 1);
        if (carry != current) std::iter_swap(rest_.begin(), std::ranges::find(rest_, carry));
      }
    }

    std::string pickMode(std::size_t id, const Choice& current)
    {
      const auto& map = entries_.at(id);
      std::vector<std::string> candidates = map.modes;
      const auto avoid = [&](const std::string& mode)
      {
        if (candidates.size() > 1) std::erase(candidates, mode);
      };
      avoid(current.mode);
      avoid(last_[id]);
      for (const auto& earlier : choices_) avoid(earlier.mode);
      std::size_t minimum = clock_;
      for (const auto& mode : candidates) minimum = (std::min)(minimum, frequency_[mode]);
      std::erase_if(candidates, [&](const auto& mode) { return frequency_[mode] != minimum; });
      if (cycle_ == 1 && std::ranges::find(candidates, map.preferred) != candidates.end())
        return map.preferred;
      return candidates[draw(0, candidates.size() - 1)];
    }

    void propose(const Choice& current)
    {
      choices_.clear();
      const auto add = [&](std::size_t id) { choices_.push_back({id, pickMode(id, current)}); };
      add(rest_.front());
      if (entries_.size() < 3) return;
      auto eligible = rest_.size();
      if (rest_.back() == current.id) --eligible;
      if (eligible > 1) add(rest_[1]);
      else
      {
        std::vector<std::size_t> oldest;
        for (std::size_t n = 0; n < entries_.size(); ++n)
          if (n != current.id && n != rest_.front()) oldest.push_back(n);
        std::ranges::sort(oldest, [&](const auto a, const auto b) { return when_[a] < when_[b]; });
        add(oldest[draw(0, (oldest.size() - 1) / 4)]);
      }
      // A server-side blind draw is equivalent to drawing at the vote
      // deadline. Never send this card to clients until the ballot closes.
      if (eligible >= 3) add(rest_[draw(2, eligible - 1)]);
      else choices_.push_back(choices_[draw(0, eligible - 1)]);
    }
  };
}
