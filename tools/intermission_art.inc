// Pictures produced with the local game's own spectator camera. This code
// never reads a desktop or another process, and never writes an image.
#include <zlib.h>

namespace Components::IntermissionArt
{
  namespace
  {
    struct Photo
    {
      std::string map;
      double aspect{};
      Game::Material material{};
      Game::MaterialTextureDef texture{};
      Game::GfxImage image{};
      const char* name;
      explicit Photo(const char* label) : name(label) {}
    };

    Photo field("briefing_level");
    Photo left("briefing_first");
    Photo right("briefing_second");
    Photo next("briefing_selected");

    bool valid(std::string_view key)
    {
      return key.size() >= 4 && key.size() <= 40 && key.starts_with("mp_") &&
          key.find_first_not_of("abcdefghijklmnopqrstuvwxyz_0123456789") == std::string_view::npos;
    }

    bool read(const std::string& map, bool wide, Header& info, std::vector<unsigned char>& pixels)
    {
      if (!valid(map)) return false;
      const auto directory = wide ? "userraw/briefings/wide/" : "userraw/briefings/";
      std::ifstream input(directory+map+".bwi", std::ios::binary|std::ios::ate);
      if (!input) return false;
      const auto size = input.tellg();
      input.seekg(0);
      if (!input.read(reinterpret_cast<char*>(&info), sizeof(info)) ||
          std::memcmp(info.magic, "IW4SHOT1", 8) || info.width < 320 || info.width > 8192 ||
          info.height < 180 || info.height > 4320 || info.width*info.height > 20000000 ||
          info.numerator == 0 || info.numerator > 16384 || info.denominator == 0 || info.denominator > 8192 ||
          info.numerator < info.denominator || info.numerator > 7*info.denominator ||
          info.length == 0 || info.length > 61000000 ||
          static_cast<std::streamoff>(size) != static_cast<std::streamoff>(info.length+sizeof(info))) return false;
      std::vector<unsigned char> data(info.length);
      if (!input.read(reinterpret_cast<char*>(data.data()), info.length)) return false;
      pixels.resize(3u * info.width * info.height);
      auto bytes = static_cast<uLongf>(pixels.size());
      return uncompress(pixels.data(), &bytes, data.data(), info.length) == Z_OK && bytes == pixels.size() &&
             crc32(0, pixels.data(), static_cast<unsigned>(bytes)) == info.checksum;
    }

    bool material(Photo& target, IDirect3DDevice9* device, const std::string& map, double aspect)
    {
      if (!device || !valid(map) || !std::isfinite(aspect) || aspect <= 0.) return false;
      if (target.map == map && std::abs(target.aspect-aspect)<1.e-6) return target.image.texture.map != nullptr;
      target.map=map;
      target.aspect=aspect;
      if (target.image.texture.map)
      {
        target.image.texture.map->Release();
        target.image.texture.map=nullptr;
      }

      Header info{};
      std::vector<unsigned char> data;
      const bool wide = wideCamera(aspect);
      if ((!wide || !read(map,true,info,data)) && !read(map,false,info,data)) return false;
      const auto region=compose(info,aspect);
      // Average source pixels for the much smaller lobby cards. This
      // eliminates shimmering on thin fences, antennae and window frames.
      const unsigned step = &target!=&field && region.width>2000 ? 4u : 1u;
      const auto width=region.width/step, height=region.height/step;
      IDirect3DTexture9* staging{};
      if (FAILED(device->CreateTexture(width,height,1,0,D3DFMT_A8R8G8B8,D3DPOOL_SYSTEMMEM,&staging,nullptr)))
        return false;
      D3DLOCKED_RECT area{};
      bool ok=false;
      if (SUCCEEDED(staging->LockRect(0,&area,nullptr,0)))
      {
        if (area.Pitch>=static_cast<int>(width*4u))
        {
          for (unsigned j=0;j<height;++j)
          {
            auto* row=reinterpret_cast<unsigned*>(static_cast<unsigned char*>(area.pBits)+static_cast<std::size_t>(j)*area.Pitch);
            const auto* src=data.data()+3u*((j*step+region.y)*info.width+region.x);
            if (step==1)
            {
              for (unsigned i=0;i<width;++i,src+=3)
                row[i]=0xff000000u|(static_cast<unsigned>(src[0])<<16)|(static_cast<unsigned>(src[1])<<8)|src[2];
              continue;
            }
            for (unsigned i=0;i<width;++i,src+=3*step)
            {
              unsigned r=8,g=8,b=8;
              for (unsigned y=0;y<4;++y)
              {
                auto* pixel=src+3u*y*info.width;
                for (unsigned x=0;x<4;++x,pixel+=3)
                {
                  r+=pixel[0]; g+=pixel[1]; b+=pixel[2];
                }
              }
              row[i]=0xff000000u|((r>>4)<<16)|((g>>4)<<8)|(b>>4);
            }
          }
          ok=true;
        }
        ok=SUCCEEDED(staging->UnlockRect(0)) && ok;
      }
      auto*& gpu=target.image.texture.map;
      ok=ok && SUCCEEDED(device->CreateTexture(width,height,1,0,D3DFMT_A8R8G8B8,D3DPOOL_DEFAULT,&gpu,nullptr)) &&
               SUCCEEDED(device->UpdateTexture(staging,gpu));
      staging->Release();
      if (!ok)
      {
        if (gpu) gpu->Release();
        gpu=nullptr;
        return false;
      }
      target.image.width=static_cast<unsigned short>(width);
      target.image.height=static_cast<unsigned short>(height);
      return true;
    }

    bool bind(Photo& target, Game::Material* base)
    {
      if (!base || base->textureCount!=1 || !base->textureTable || !base->textureTable[0].u.image)
        return false;
      target.material=*base;
      target.material.info.name=target.name;
      target.material.textureTable=&target.texture;
      target.texture=base->textureTable[0];
      target.texture.samplerState=static_cast<char>(0xe2);
      target.texture.u.image=&target.image;
      const auto map=target.image.texture.map;
      const auto w=target.image.width;
      const auto h=target.image.height;
      target.image=*base->textureTable[0].u.image;
      target.image.name=target.name;
      target.image.texture.map=map;
      target.image.width=w;
      target.image.height=h;
      target.image.depth=1;
      target.image.noPicmip=true;
      target.image.delayLoadPixels=false;
      target.image.useSrgbReads=false;
      return true;
    }

    Game::menuDef_t* page{};
    Game::Material* original{};
    Game::menuDef_t* preload{};
    std::array<Game::rectDef_s,3> savedRect{},savedClient{};
    Game::Material* savedBackground{};
    Game::Material* neutral{};

    std::string selected(const char* key)
    {
      if (!Game::Dvar_FindVar(key)) return {};
      const auto* text = Game::Dvar_GetVariantString(key);
      return text ? text : "";
    }

    void reset()
    {
      for (auto* photo : {&field,&left,&right,&next})
      {
        if (photo->image.texture.map) photo->image.texture.map->Release();
        photo->image.texture.map=nullptr;
        photo->map.clear();
      }
    }

    void poster(Game::menuDef_t* board, const char* key, Photo& photo, const char* itemName, double aspect)
    {
      const auto map=selected(key);
      if (!board || !valid(map)) return;
      for (int i=0;i<board->itemCount;++i)
      {
        auto* item=board->items[i];
        if (!item || !item->window.name || std::strcmp(item->window.name,itemName)) continue;
        auto& window=item->window;
        if (photo.map==map && photo.image.texture.map && window.background==&photo.material) return;
        const bool ok=material(photo,*Game::dx_ptr,map,aspect);
        window.background=ok ? &photo.material : neutral;
        for (auto& f:window.foreColor) f=1.f;
        if (!ok) window.foreColor[3]=0.f;
        return;
      }
    }

    void frame()
    {
      if (!neutral || !*Game::dx_ptr || !Game::uiContext || !FrontEnd::enabled()) return;
      const auto state=Game::CL_GetLocalClientConnectionState(0);
      if (page && state>=Game::CA_CONNECTING && state<=Game::CA_PRIMED)
      {
        if (page!=Game::Menus_FindByName(Game::uiContext,"connect")) return;
        auto& win=page->items[0]->window;
        const auto w=Renderer::Width(),h=Renderer::Height();
        const std::string map(Game::loadingMapName,strnlen_s(Game::loadingMapName,60));
        const auto ok = w>0 && h>0 && valid(map) && material(field,*Game::dx_ptr,map,static_cast<double>(w)/h);
        // IW4 draws its cached connect page during synchronous zone loads.
        // Set both pointers before that load starts, including on rotations.
        win.background=ok ? &field.material : original;
        if (preload) preload->items[0]->window.background=win.background;
      }
      if (state!=Game::CA_ACTIVE || !Game::cgArray || !Game::cgArray[0].snap ||
          Game::cgArray[0].predictedPlayerState.pm_type!=Game::PM_INTERMISSION || selected("bwl_active")!="1") return;
      auto* board=Game::Menus_FindByName(Game::uiContext,"bw_intermission");
      if (!board || !Game::Menus_MenuIsInStack(Game::uiContext,board)) return;
      if (selected("bwl_locked")=="1") poster(board,"bwl_mapnext",next,"bwl_photo_next",251./141.);
      else
      {
        poster(board,"bwl_mapa",left,"bwl_photo_a",110./61.);
        poster(board,"bwl_mapb",right,"bwl_photo_b",110./61.);
      }
    }
  }

  void init()
  {
    Renderer::OnDeviceRecoveryBegin(reset);
    Scheduler::Loop(frame,Scheduler::Pipeline::MAIN);
  }

  void release(Game::menuDef_t* active)
  {
    if (active && active==preload && active->items && active->itemCount>=3)
    {
      // The CGame restart reloads disk menus while IW4 is still painting
      // the original connect page. Its replacement outlives the disk copy.
      const auto state=Game::CL_GetLocalClientConnectionState(0);
      if (state>=Game::CA_CONNECTING && state<=Game::CA_PRIMED && FrontEnd::enabled() &&
          active->items[0] && active->items[0]->window.background==&field.material &&
          field.image.texture.map && field.map==std::string_view(Game::loadingMapName,strnlen_s(Game::loadingMapName,60)))
      {
        page=nullptr;
        neutral=nullptr;
        return;
      }
      for (int i=0;i<3;++i)
      {
        if (!active->items[i]) continue;
        auto& w=active->items[i]->window;
        w.rect=savedRect[i];
        w.rectClient=savedClient[i];
        if (!i && (w.background==&field.material || w.background==original))
          w.background=savedBackground;
      }
    }
    page=nullptr;
    preload=nullptr;
    original=nullptr;
    neutral=nullptr;
  }

  void adapt(const std::string& file, std::string& data)
  {
    if (!file.ends_with("connect.menu") || !FrontEnd::enabled() || data.find("name \"connect\"")==std::string::npos ||
        data.find("background \"$levelbriefing\"")==std::string::npos) return;
    auto update=[&data](std::string_view old, std::string_view replacement)
    {
      const auto i=data.find(old);
      if (i!=std::string::npos) data.replace(i,old.size(),replacement);
    };
    update("rect -426.667 -240 853.333 480 2 2","rect 0 0 640 480 4 4");
    update("rect -426.667 -236 853.333 -400 2 1","rect 0 -236 640 -400 4 1");
    update("rect -426.667 -163 853.333 200 2 3","rect 0 -163 640 200 4 3");
  }

  void walk(Game::menuDef_t* active)
  {
    release(active);
    const bool retained=active && active==preload;
    auto* context=Game::uiContext;
    if (!FrontEnd::enabled() || !context || context->menuCount<=0 || context->menuCount>640) return;
    auto* menu=Game::Menus_FindByName(context,"connect");
    auto* base=Game::DB_FindXAssetHeader(Game::ASSET_TYPE_MATERIAL,"ui_cursor").material;
    if (!menu || menu->itemCount<3 || !menu->items || !menu->items[0]) return;
    auto& first=menu->items[0]->window;
    if (!first.background || !first.background->info.name ||
        std::strcmp(first.background->info.name,"$levelbriefing")) return;
    for (auto* entry:{&field,&left,&right,&next})
      if (!bind(*entry,base)) return;
    page=menu;
    original=first.background;
    neutral=base;
    preload=nullptr;
    if (active && active!=page && active->items && active->itemCount>=3 && active->items[0] &&
        (active->items[0]->window.background==original || active->items[0]->window.background==&field.material))
      preload=active;
    for (auto* candidate : {page,preload})
    {
      for (int j=0;j<3;++j)
      {
        if (!candidate || !candidate->items[j]) continue;
        auto& win=candidate->items[j]->window;
        if (candidate==preload && !retained)
        {
          savedRect[j]=win.rect;
          savedClient[j]=win.rectClient;
          if (!j) savedBackground=win.background;
        }
        if (j && (!win.background || !win.background->info.name ||
            std::strcmp(win.background->info.name,"gradient_bottom"))) continue;
        auto& r=win.rectClient;
        r.x=0; r.w=640.f; r.horzAlign=4;
        if (!j) {r.y=0; r.h=480.f; r.vertAlign=4;}
        win.rect=r;
      }
    }
    // A synchronous level load can continue rendering for many frames
    // before the next scheduler tick.
    const auto state=Game::CL_GetLocalClientConnectionState(0);
    if (state>=Game::CA_CONNECTING && state<=Game::CA_PRIMED) frame();
  }
}
