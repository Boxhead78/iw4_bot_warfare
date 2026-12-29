// User-side main-menu scenes. No change to network, input or menu actions.
#include "Renderer.hpp"

namespace Components::FrontEnd
{
    namespace
    {
        constexpr unsigned AtlasWidth = 4096;
        constexpr unsigned AtlasHeight = 2048;
        constexpr unsigned PlateWidth = 1935;
        constexpr unsigned PlateHeight = 812;

        struct Scene
        {
            Game::Material material{};
            Game::MaterialTextureDef texture{};
            Game::GfxImage image{};
            Game::MaterialTechniqueSet techniques{};
            Game::MaterialTechnique technique{};
            Game::MaterialPixelShader shader{};
            Game::MaterialShaderArgument args[24]{};
            std::vector<std::uint8_t> bytes;
            unsigned width{}, height{};
            const char* name{};
            unsigned int* program{};
            std::size_t count{};
            bool bound{};
        };
        Scene landing, multiplayer;
        alignas(16) float clockAndLens[4]{0.f, 12.f, 16.f/9.f, 0.f};
        std::atomic<bool> lobby{false};
        std::vector<std::uint8_t> zones;
        struct Change { std::uint32_t minute; std::uint8_t band, offset; };
        std::vector<Change> calendar;
        std::array<std::uint8_t,256> currentOffsets{};
        std::uint32_t previousMinute = UINT_MAX;
        bool initialized{};
        bool rebuild{};
        std::atomic<bool> haveScene{false};

        template<typename T>
        bool number(std::istream& s, T& dest)
        {
            return static_cast<bool>(s.read(reinterpret_cast<char*>(&dest),sizeof(dest)));
        }


        bool enabled()
        {
            const auto* variable=*Game::fs_gameDirVar;
            if(!variable || !variable->current.string) return false;
            const auto* game=variable->current.string;
            return !*game || !_stricmp(game,"mods/mp_bots") || !_stricmp(game,"mods\\mp_bots");
        }

        // Do not override shared music files, the SP menu or custom mod aliases.
        // On a filesystem restart restore the stock basename if we changed it.
        void selectTrack()
        {
            static const char stock[]="hz_t_oilrig_themestealth_v1.mp3";
            static const char local[]="bw_frontend.wav";
            static float beforeMin = 0.f, beforeMax = 0.f;
            auto* list=Game::DB_FindXAssetHeader(Game::ASSET_TYPE_SOUND,"music_mainmenu_mp").sound;
            if(!list || list->count!=1 || !list->head) return;
            auto* file=list->head->soundFile;
            if(!file || file->type!=Game::SAT_STREAMED) return;
            auto& stream=file->u.streamSnd.filename.info.raw;
            if(!stream.dir || !stream.name || _stricmp(stream.dir,"music")) return;
            if(stream.name!=local && _stricmp(stream.name,stock)) return;
            if(enabled())
            {
                std::ifstream music("userraw/sound/music/bw_frontend.wav",std::ios::binary|std::ios::ate);
                std::uint32_t riff{};
                if(music && music.tellg()==21196844 && music.seekg(0) && number(music,riff) && riff==0x46464952)
                {
                    if(stream.name != local)
                    {
                        beforeMin = list->head->volMin;
                        beforeMax = list->head->volMax;
                        list->head->volMin = std::min(beforeMin * 2.f, 1.f);
                        list->head->volMax = std::min(beforeMax * 2.f, 1.f);
                        stream.name = local;
                    }
                    return;
                }
            }
            if(stream.name == local)
            {
                list->head->volMin = beforeMin;
                list->head->volMax = beforeMax;
                stream.name = stock;
            }
        }

        bool loadTables()
        {
            std::ifstream a("userraw/briefing/earth.dat",std::ios::binary);
            std::ifstream b("userraw/briefing/operators.bgra",std::ios::binary);
            char magic[8]{};
            std::uint32_t width{}, height{}, bands{}, events{};
            if(!a || !b || !number(a,magic) || memcmp(magic,"BWEARTH1",8)
               || !number(a,width)|| !number(a,height) || width != AtlasWidth || height != AtlasHeight
               || !number(a,bands) || !number(a,events) || !bands || bands > 256u || events < bands || events > 32768u)
                return false;

            calendar.resize(events);
            std::uint32_t last{};
            std::array<bool,256> known{};
            for(auto& c: calendar)
            {
                if(!number(a,c.minute) || c.minute<last || !number(a,c.band) || c.band>=bands
                   || !number(a,c.offset) || c.offset<72 || c.offset>184) return false;
                last=c.minute;
                if(c.minute==0) known[c.band]=true;
            }
            multiplayer.bytes.resize(AtlasWidth*AtlasHeight*4);
            landing.bytes.resize(PlateWidth*PlateHeight*4);
            if(!a.read(reinterpret_cast<char*>(multiplayer.bytes.data()),static_cast<std::streamsize>(multiplayer.bytes.size())) ||
               !b.read(reinterpret_cast<char*>(landing.bytes.data()),static_cast<std::streamsize>(landing.bytes.size())) ||
               a.peek()!=EOF || b.peek()!=EOF) return false;
            zones.resize(AtlasWidth*AtlasHeight);
            for(std::size_t i=0;i<zones.size();++i)
            {
                zones[i]=multiplayer.bytes[4*i+3];
                if(!known[zones[i]]) return false;
            }
            multiplayer.name="briefing_orbit";
            multiplayer.width=width;
            multiplayer.height=height;
            multiplayer.program=OrbitProgram;
            multiplayer.count=std::size(OrbitProgram);
            landing.name="briefing_landing";
            landing.width=PlateWidth;
            landing.height=PlateHeight;
            landing.program=LandingProgram;
            landing.count=std::size(LandingProgram);
            return true;
        }

        bool tick()
        {
            const auto time = std::chrono::system_clock::now().time_since_epoch();
            const auto seconds = std::chrono::duration_cast<std::chrono::seconds>(time).count();
            const auto minutes = static_cast<std::uint32_t>(seconds/60);
            const auto elapsed = std::chrono::steady_clock::now().time_since_epoch();
            const auto millis = std::chrono::duration_cast<std::chrono::milliseconds>(elapsed).count();
            static const auto born = millis;
            clockAndLens[0] = static_cast<float>((millis-born)%120000)/120000.f;
            clockAndLens[1] = static_cast<float>(seconds%86400)/3600.f;
            static auto previousFrame = born;
            const auto dt = static_cast<float>(std::min<std::int64_t>(millis-previousFrame,250));
            previousFrame = millis;
            const float target=lobby.load(std::memory_order_relaxed) ? 1.f : 0.f;
            clockAndLens[3] += (target-clockAndLens[3])*(1.f-std::exp(-dt/112.f));
            const int w=Renderer::Width(), h=Renderer::Height();
            if(w>0 && h>0)
                clockAndLens[2] = static_cast<float>(w)/static_cast<float>(h);
            if(minutes==previousMinute) return false;
            previousMinute = minutes;
            std::array<std::uint8_t,256> next{};
            for(const auto& change: calendar)
            {
                if(change.minute>minutes) break;
                next[change.band]=change.offset;
            }
            if(next==currentOffsets) return false;
            currentOffsets=next;
            for(std::size_t i=0;i<zones.size();++i)
                multiplayer.bytes[4*i+3]=next[zones[i]];
            return true;
        }

        bool copyToGpu(IDirect3DDevice9* device, Scene& s)
        {
            IDirect3DTexture9* staging{};
            if(FAILED(device->CreateTexture(s.width,s.height,1,0,D3DFMT_A8R8G8B8,D3DPOOL_SYSTEMMEM,&staging,nullptr)))
                return false;
            D3DLOCKED_RECT rect{};
            bool ready = false;
            if(SUCCEEDED(staging->LockRect(0,&rect,nullptr,0)))
            {
                if(rect.Pitch >= static_cast<int>(s.width*4u))
                {
                    for(unsigned y=0;y<s.height;++y)
                        memcpy(static_cast<unsigned char*>(rect.pBits)+static_cast<std::size_t>(y)*rect.Pitch,
                               s.bytes.data()+static_cast<std::size_t>(y)*s.width*4u,s.width*4u);
                    ready = true;
                }
                ready = SUCCEEDED(staging->UnlockRect(0)) && ready;
            }
            if(ready) ready=SUCCEEDED(device->UpdateTexture(staging,s.image.texture.map));
            staging->Release();
            return ready;
        }

        void release(Scene& s)
        {
            if(s.image.texture.map) s.image.texture.map->Release();
            s.image.texture.map=nullptr;
            if(s.shader.prog.ps) s.shader.prog.ps->Release();
            s.shader.prog.ps=nullptr;
        }

        bool create(IDirect3DDevice9* device, Scene& s)
        {
            if(s.image.texture.map && s.shader.prog.ps) return true;
            if(!device || FAILED(device->CreateTexture(s.width,s.height,1,0,D3DFMT_A8R8G8B8,D3DPOOL_DEFAULT,
                                                       &s.image.texture.map,nullptr)) ||
               !copyToGpu(device,s) || FAILED(device->CreatePixelShader(reinterpret_cast<const DWORD*>(s.program),
                                                                        &s.shader.prog.ps)))
            {
                release(s);
                return false;
            }
            return true;
        }

        bool bind(Scene& s)
        {
            auto* base=Game::DB_FindXAssetHeader(Game::ASSET_TYPE_MATERIAL,"ui_cursor").material;
            auto* set=Game::DB_FindXAssetHeader(Game::ASSET_TYPE_TECHNIQUE_SET,"2d").techniqueSet;
            if(!base || !set || base->textureCount!=1 || !base->textureTable || !base->textureTable[0].u.image)
                return false;
            auto* tech=set->techniques[Game::TECHNIQUE_UNLIT];
            if(!tech || tech->passCount!=1) return false;
            const auto& original=tech->passArray[0];
            const int count=original.perPrimArgCount+original.perObjArgCount+original.stableArgCount;
            if(count<=0 || count>=static_cast<int>(std::size(s.args)) || !original.args) return false;
            s.material=*base;
            s.material.info.name=s.name;
            s.material.textureTable=&s.texture;
            s.material.techniqueSet=&s.techniques;
            s.texture=base->textureTable[0];
            s.texture.samplerState=static_cast<char>(0xe2);
            s.texture.u.image=&s.image;
            const auto map=s.image.texture.map;
            s.image=*base->textureTable[0].u.image;
            s.image.name=s.name;
            s.image.texture.map=map;
            s.image.width=static_cast<unsigned short>(s.width);
            s.image.height=static_cast<unsigned short>(s.height);
            s.image.depth=1;
            s.image.noPicmip=true;
            s.image.delayLoadPixels=false;
            s.image.useSrgbReads=false;
            s.techniques=*set;
            s.techniques.name=s.name;
            s.techniques.remappedTechniqueSet=&s.techniques;
            s.techniques.techniques[Game::TECHNIQUE_UNLIT]=&s.technique;
            s.technique=*tech;
            s.technique.name=s.name;
            auto& pass=s.technique.passArray[0];
            s.shader.name=s.name;
            s.shader.prog.loadDef={s.program,static_cast<unsigned short>(s.count),1};
            pass.pixelShader=&s.shader;
            std::copy_n(original.args,count,s.args);
            bool sampler{};
            for(int i=0;i<count;++i)
            {
                auto& arg=s.args[i];
                if(arg.type==Game::MTL_ARG_MATERIAL_PIXEL_SAMPLER)
                {
                    arg.dest=0;
                    arg.u.nameHash=s.texture.nameHash;
                    sampler=true;
                }
            }
            if(!sampler) return false;
            auto& extra=s.args[count];
            extra.type=Game::MTL_ARG_LITERAL_PIXEL_CONST;
            extra.dest=160;
            extra.u.literalConst=clockAndLens;
            pass.args=s.args;
            ++pass.stableArgCount;
            s.bound=true;
            return true;
        }

        bool ensure()
        {
            if(!initialized || rebuild)
            {
                if(!*Game::dx_ptr) return false;
                rebuild=false;
                initialized=true;
                if(calendar.empty() && !loadTables())
                {
                    std::vector<std::uint8_t>().swap(multiplayer.bytes);
                    std::vector<std::uint8_t>().swap(landing.bytes);
                    std::vector<std::uint8_t>().swap(zones);
                    calendar.clear();
                    return false;
                }
                tick();
                haveScene=create(*Game::dx_ptr,landing) && create(*Game::dx_ptr,multiplayer)
                    && bind(landing) && bind(multiplayer);
                if(!haveScene)
                {
                    release(landing);
                    release(multiplayer);
                }
            }
            return haveScene;
        }

        void init()
        {
            Scheduler::Loop([]()
            {
                auto* context=Game::uiContext;
                bool shift=false;
                if(context && context->openMenuCount>0 && context->openMenuCount<=16)
                {
                    for(int i=context->openMenuCount-1; i>=0;--i)
                    {
                        auto* menu=context->menuStack[i];
                        if(!menu || !menu->window.name) continue;
                        const std::string_view name=menu->window.name;
                        if(!menu->fullScreen && name!="cac_popup" && name!="popup_callsign" && name!="bw_loadouts" &&
                           name!="bw_intermission" && name!="bw_class_editor") continue;
                        shift = name=="cac_popup" || name=="popup_callsign" || name=="bw_loadouts" ||
                                name=="bw_intermission" || name=="bw_class_editor" ||
                                name.starts_with("menu_cac_") || name=="menu_xboxlive_privatelobby" || name=="menu_xboxlive_lobby" ||
                                name=="menu_systemlink" || name=="menu_systemlink_join" || name.starts_with("settings_");
                        break;
                    }
                }
                lobby.store(shift,std::memory_order_relaxed);
            },Scheduler::Pipeline::MAIN);
            Renderer::OnBackendFrame([](IDirect3DDevice9* device)
            {
                if(haveScene && tick() && multiplayer.image.texture.map)
                    copyToGpu(device,multiplayer);
            });
            Renderer::OnDeviceRecoveryBegin([]()
            {
                release(landing);
                release(multiplayer);
            });
            Renderer::OnDeviceRecoveryEnd([]()
            {
                // A device reset preserves the UI. A full vid_restart calls
                // this signal before CL_InitRenderer has a device. In that case
                // recreate the materials when the UI is loaded again.
                if(haveScene && !*Game::dx_ptr)
                {
                    haveScene=false;
                    rebuild=true;
                }
                else if(haveScene)
                {
                    haveScene=create(*Game::dx_ptr,landing) && create(*Game::dx_ptr,multiplayer);
                }
            });
        }

        Game::Material* find(const std::string& name)
        {
            if(haveScene)
            {
                if(name==landing.name) return &landing.material;
                if(name==multiplayer.name) return &multiplayer.material;
            }
            return nullptr;
        }


        void walk()
        {
            // The private match and classes use the original compiled menu
            // items. Only exchange the complete five-piece foreground-free
            // backdrop. No list, focus, callback or map-preview item is moved.
            auto* context=Game::uiContext;
            selectTrack();
            if(!enabled() || !haveScene || !context || context->menuCount<1 || context->menuCount>640) return;
            constexpr std::string_view art[] = {
                "mw2_main_background","mw2_main_cloud_overlay","mw2_main_cloud_overlay",
                "mockup_bg_glow","mockup_bg_glow"
            };
            for(int i=0;i<context->menuCount;++i)
            {
                auto* menu=context->Menus[i];
                if(!menu || !menu->window.name || !menu->items || menu->itemCount<5)
                    continue;
                // The lobby, class and reward screens are popups so they can be
                // reached mid-match. Their absolute backdrop has three layers.
                const std::string_view name=menu->window.name;
                const bool strikes=name=="bw_intermission" || name=="bw_class_editor"
                    || name=="bw_loadouts" || name=="bw_assault"
                    || name=="bw_support" || name=="bw_specialist";
                if(!menu->fullScreen && !strikes) continue;
                constexpr std::string_view sheets[] = {
                    "mw2_main_background","mw2_main_cloud_overlay","mockup_bg_glow"
                };
                const auto* expected=strikes?sheets:art;
                const auto count=strikes?std::size(sheets):std::size(art);
                bool match=true;
                for(std::size_t j=0;j<count;++j)
                {
                    auto* item=menu->items[j];
                    if(!item || item->visibleExp || item->action || item->onFocus
                        || !(item->window.staticFlags&0x100000) || item->window.style!=3
                        || !item->window.background || !item->window.background->info.name
                        || expected[j]!=item->window.background->info.name)
                    {
                        match=false;
                        break;
                    }
                }
                if(!match) continue;
                const auto& rect=menu->items[0]->window.rectClient;
                if(rect.w!=640.f || rect.h!=480.f || rect.horzAlign!=4 || rect.vertAlign!=4) continue;
                menu->items[0]->window.background=&multiplayer.material;
                for(std::size_t j=1;j<count;++j)
                    menu->items[j]->window.style=0;
            }
        }

        void adapt(const std::string& file, std::string& data)
        {
            std::string key=file;
            std::replace(key.begin(),key.end(),'\\','/');
            // The mod list consumes Enter as a listbox key. Keep the
            // existing launch command but dispatch it on the menu's key
            // handler, with the same choices as the visible mouse actions.
            if(key=="ui_mp/mods_menu.menu")
            {
                if(!enabled()) return;
                const auto back=data.find("MENU_ON_ESC(close self;)");
                constexpr std::string_view run=R"(MENU_EXEC_KEYINT(13, uiScript "RunMod";))";
                const auto keyAt=data.find(run);
                if(back!=std::string::npos && keyAt!=std::string::npos && keyAt>back &&
                   data.find("\"modlist\"")!=std::string::npos && data.find("\"unloadMod\"")!=std::string::npos)
                {
                    data.erase(keyAt,run.size());
                    data.insert(back,R"menu(
        execKeyInt 13
        {
            if (getfocuseditemname() == "modlist" || getfocuseditemname() == "loadMod")
            {
                play CHOICE_CLICK_SOUND;
                uiScript "RunMod";
            }
            if (getfocuseditemname() == "unloadMod")
            {
                play CHOICE_CLICK_SOUND;
                uiScript "ClearMods";
            }
            if (getfocuseditemname() == "back")
            {
                close self;
            }
        }
        )menu");
                }
                return;
            }
            if(key!="ui_mp/main_text.menu" && key!="ui_mp/bg.inc") return;
            if(!enabled() || !ensure()) return;
            if(key=="ui_mp/main_text.menu")
            {
                const auto pos=data.find("#include \"ui_mp/bg.inc\"");
                if(pos==std::string::npos) return;
                const auto title=data.find("\"IW4x\"");
                data.insert(pos,"#define BRIEFING_OPENING\n");
                const auto label=data.find("LOGO_GAME",pos);
                if(label!=std::string::npos)
                    data.replace(label,9,R"menu(
itemDef
{
    rect 10 5 205 50 1 1
    style 3
    visible 1
    forecolor 1 1 1 1
    background "logo_cod2"
    decoration
}
)menu");
                // The native class and player-card pickers open above
                // main_text. Cover that menu, including its news and hints,
                // only while one of these non-fullscreen panels is visible.
                const auto outer=data.rfind('}');
                const auto close=outer==std::string::npos || outer==0 ? std::string::npos : data.rfind('}',outer-1);
                if(close!=std::string::npos && close>pos && data.find("\"hint_area\"",pos)<close)
                    data.insert(close,R"menu(
itemDef
{
    rect 0 0 640 480 4 4
    style 3
    decoration
    forecolor 1 1 1 1
    background "briefing_orbit"
    visible when (menuisopen("cac_popup") || menuisopen("popup_callsign") || menuisopen("bw_loadouts"))
}
)menu");
                if(title<pos) data.replace(title,6,"\"@MENU_MULTIPLAYER_CAPS\"");
                return;
            }
            const auto end=data.find("#ifndef DISABLE_SIDEBAR");
            if(end==std::string::npos) return;
            data.replace(0,end,R"menu(
#define BACKGROUND_IN_MATCH (dvarBool("cl_ingame") || dvarBool("sv_running"))
#ifdef BACKGROUND_PC_OPTIONS
#define SIDEBAR_PANEL_VIS when (!BACKGROUND_IN_MATCH)
#else
#define SIDEBAR_PANEL_VIS 1
#endif
itemDef
{
    rect 0 0 640 480 4 4
    style 3
    decoration
    forecolor 0 0 0 0.4
    background "white"
    visible when (BACKGROUND_IN_MATCH)
}
itemDef
{
    rect 0 0 640 480 4 4
    style 3
    decoration
    forecolor 1 1 1 1
#ifdef BRIEFING_OPENING
    background "briefing_landing"
#else
    background "briefing_orbit"
#endif
    visible when (!BACKGROUND_IN_MATCH)
}
)menu");
        }
    }
}
