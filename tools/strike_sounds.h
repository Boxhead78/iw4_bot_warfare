// Optional loaders for the project's short mono position-dependent field cues.
// Included only when building the private OAT linker. All channels use PCM16 at 22.05 kHz.
#pragma once

#include "Asset/AssetRegistration.h"
#include "Game/IW4/IW4.h"
#include "ObjLoading.h"
#include <istream>
#include <string>

namespace IW4::field_audio
{
    class Sample final : public AssetCreator<AssetLoadedSound>
    {
        MemoryManager& m_memory;
        ISearchPath& m_search;

    public:
        Sample(MemoryManager& memory, ISearchPath& search) : m_memory(memory), m_search(search) {}

        AssetCreationResult CreateAsset(const std::string& name, AssetCreationContext& context) override
        {
            if (!name.starts_with("bw_") || name.find_first_not_of("abcdefghijklmnopqrstuvwxyz_.0123456789") != std::string::npos)
                return AssetCreationResult::NoAction();
            const auto file = m_search.Open("sound/" + name + ".pcm");
            if (!file.IsOpen())
                return AssetCreationResult::NoAction();

            auto& in = *file.m_stream;
            in.seekg(0, std::ios::end);
            const auto length = static_cast<std::streamoff>(in.tellg());
            if (length <= 0 || length > 44100 * 10 || (length & 1))
                return AssetCreationResult::Failure();
            in.seekg(0, std::ios::beg);
            auto* sample = m_memory.Alloc<LoadedSound>();
            *sample = {};
            sample->name = m_memory.Dup(name.c_str());
            auto& sound = sample->sound;
            sound.info.format = 1;
            sound.info.data_len = static_cast<unsigned>(length);
            sound.info.rate = 22050;
            sound.info.bits = 16;
            sound.info.channels = 1;
            sound.info.samples = sound.info.data_len / 2;
            sound.info.block_size = 2;
            sound.data = m_memory.Alloc<char>(sound.info.data_len);
            if (!in.read(sound.data, static_cast<std::streamsize>(length)))
                return AssetCreationResult::Failure();
            return AssetCreationResult::Success(context.AddAsset<AssetLoadedSound>(name, sample));
        }
    };

    class Cue final : public AssetCreator<AssetSound>
    {
        MemoryManager& m_memory;
        ISearchPath& m_search;

    public:
        Cue(MemoryManager& memory, ISearchPath& search) : m_memory(memory), m_search(search) {}

        AssetCreationResult CreateAsset(const std::string& name, AssetCreationContext& context) override
        {
            if (!name.starts_with("bw_") || name.find_first_not_of("abcdefghijklmnopqrstuvwxyz_0123456789") != std::string::npos)
                return AssetCreationResult::NoAction();
            const auto file = m_search.Open("soundaliases/" + name + ".cue");
            if (!file.IsOpen())
                return AssetCreationResult::NoAction();
            int loop = 0;
            float volume = 0, low = 0, high = 0, nearRange = 0, reach = 0;
            if (!(*file.m_stream >> loop >> volume >> low >> high >> nearRange >> reach)
                || (loop != 0 && loop != 1) || !(0 < volume && volume <= 1)
                || !(0.5f <= low && low <= high && high <= 2)
                || !(nearRange >= 0 && reach > nearRange && reach <= 8192))
                return AssetCreationResult::Failure();

            // The three alert calls stream from the game's installed IWD.
            // Never read a game sample into the linked zone.
            const bool local = name == "bw_call_a" || name == "bw_call_b" || name == "bw_call_c";
            auto* sample = local ? nullptr : context.LoadDependency<AssetLoadedSound>(name + ".wav");
            auto* curve = context.LoadDependency<AssetSoundCurve>("bw_field");
            if ((!local && !sample) || !curve)
                return AssetCreationResult::Failure();
            auto* list = m_memory.Alloc<snd_alias_list_t>();
            auto* alias = m_memory.Alloc<snd_alias_t>();
            auto* link = m_memory.Alloc<SoundFile>();
            auto* mix = m_memory.Alloc<SpeakerMap>();
            *alias = {};
            *mix = {};
            *link = {};
            mix->name = m_memory.Dup("default");
            mix->isDefault = true;
            for (int input = 0; input < 2; ++input)
            {
                for (auto& matrix : mix->channelMaps[input])
                {
                    matrix.speakerCount = 2;
                    for (int side = 0; side < 2; ++side)
                    {
                        auto& speaker = matrix.speakers[side];
                        speaker.speaker = side;
                        speaker.numLevels = input + 1;
                        speaker.levels[input == 0 ? 0 : side] = input == 0 ? 0.707107f : 1.0f;
                    }
                }
            }
            link->type = local ? SAT_STREAMED : SAT_LOADED;
            link->exists = 1;
            if (local)
            {
                link->u.streamSnd.dir = m_memory.Dup("amb_elements");
                const auto clip = name == "bw_call_a" ? "elm_dog10.wav" : name == "bw_call_b" ? "elm_dog11.wav" : "elm_dog12.wav";
                link->u.streamSnd.name = m_memory.Dup(clip);
            }
            else
                link->u.loadSnd = sample->Asset();
            list->aliasName = m_memory.Dup(name.c_str());
            list->head = alias;
            list->count = 1;
            alias->aliasName = list->aliasName;
            alias->soundFile = link;
            alias->volMin = alias->volMax = volume;
            alias->pitchMin = low;
            alias->pitchMax = high;
            alias->distMin = nearRange;
            alias->distMax = reach;
            alias->flags = (3 << 9) | (static_cast<int>(link->type) << 7) | loop;
            alias->slavePercentage = 1;
            alias->probability = 1;
            alias->volumeFalloffCurve = curve->Asset();
            alias->speakerMap = mix;

            AssetRegistration<AssetSound> registration(name, list);
            registration.AddDependency(sample);
            registration.AddDependency(curve);
            return AssetCreationResult::Success(context.AddAsset(std::move(registration)));
        }
    };
}
