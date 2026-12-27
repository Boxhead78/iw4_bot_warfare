"""Temporary reward weapons have independent ammo pools and no class slots."""
from __future__ import annotations

from dataclasses import replace
import re

import arsenal_profiles as profiles

BELT = "m240_none_none_bwdeathmachine_mp"
LAUNCHER = "m79_none_none_bwwarmachine_mp"


def definition(belt: bool) -> dict:
    # Reuse common view sway and stance data. The ready, fire and reload
    # clips must agree with the view rig, including when aiming.
    # Keep the loader defaults independent from class balance, custom
    # parts and future changes to the AUG's unlocks and animation set.
    base = profiles.Profile("aug", "", "steyr_lmg", "steyr_lmg", "aug", "aug", "steyr",
                            30, 76, 35, 23, 860, 1780, 248, 2390, 2940, 1.08, 0.95)
    if belt:
        info = replace(base, label="Death Machine", animation="m240_hb", icon="m240", sound="m240",
                       magazine=150, interval=52, near=54, far=38, range_start=1050, range_end=2640,
                       ads=390, speed=0.76, kick=1.12)
    else:
        info = replace(base, label="War Machine", animation="m79", icon="m79", sound="m79",
                       magazine=6, interval=385, near=120, far=110, range_start=650, range_end=1560,
                       ads=305, speed=0.89, reload=2400, empty=2400, kick=1.38)
    common = profiles.definition(info, ())
    w = {k: v for k, v in common.items() if not re.fullmatch(r"(gun|world)Model\d+", k)}
    family = "m240" if belt else "m79"
    # Keep the mounted hand clips. Both issued models, their effect
    # sockets and the identification artwork are part of this package.
    rig = "bw_rotary" if belt else "bw_cylinder"
    badge = "bw_badge_deathmachine" if belt else "bw_badge_warmachine"
    w.update(gunModel="viewmodel_" + rig, worldModel="weapon_" + rig,
             playerAnimType="mg" if belt else "m203", hideTags="",
             hudIcon=badge, ammoCounterIcon=badge, killIcon=badge,
             hudIconRatio="1:1", ammoCounterIconRatio="1:1", killIconRatio="1:1",
             firstRaiseAnim=w["raiseAnim"], reloadEmptyAnim=w["reloadAnim"],
             adsUpAnim=f"viewmodel_{family}_ads_up", adsDownAnim=f"viewmodel_{family}_ads_down",
             inheritsPerks=0, noAmmoPickup=1, dropAmmoMin=0, dropAmmoMax=0, ammoDropClipPercentMin=0,
             ammoDropClipPercentMax=0, fireRumble="heavygun_fire")
    if belt:
        w.update(weaponClass="mg", ammoCounterClip="Beltfed", startAmmo=150, maxAmmo=150,
                 penetrateType="large", impactType="bullet_ap", hipSpreadStandMin=2.8,
                 viewFlashEffect="muzzleflashes/saw_flash_view", worldFlashEffect="muzzleflashes/saw_flash_wv",
                 tracerType="fmj_tracer")
    else:
        w.update(weaponClass="rocketlauncher", weaponType="projectile", fireType="Single Shot",
                 ammoCounterClip="Rocket", startAmmo=12, maxAmmo=12, penetrateType="none", impactType="grenade_explode",
                 rifleBullet=0, noPartialReload=1, explosionRadius=170, explosionRadiusMin=39,
                 explosionInnerDamage=164, explosionOuterDamage=18, projectileSpeed=2350,
                 projectileActivateDist=65, projectileLifetime=3.5, projImpactExplode=1,
                 projectileModel="projectile_m203grenade", projExplosionEffect="explosions/grenadeexp_default",
                 projExplosionSound="grenade_explode_default", projTrailEffect="smoke/smoke_geotrail_m203",
                 viewFlashEffect="muzzleflashes/m203_flshview", reloadSound="weap_m203_reload_npc",
                 reloadEmptySound="weap_m203_reload_npc", hipSpreadStandMin=1.7)
        for key in ("tracerType", "viewShellEjectEffect", "worldShellEjectEffect"):
            del w[key]
        # An omitted cone defaults to zero. A nearby burst would light
        # up and play its sound but only direct projectile hits would hurt.
        w["damageConeAngle"] = 180
    return w


def files(*, compact=False, recordings=False) -> dict[str, bytes]:
    result = {}
    for key in (BELT, LAUNCHER):
        fields = definition(key == BELT)
        if recordings:
            if not compact:
                raise ValueError("Reward recordings need the local zone")
            from field_audio import apply_reward

            apply_reward(fields, key == BELT)
        if key == BELT and compact:
            import field_rotary

            field_rotary.install(fields)
        if any("\\" in str(value) or "\0" in str(value) for value in fields.values()):
            raise ValueError(f"Bad reward field for {key}")
        body = "WEAPONFILE" + "".join(f"\\{k}\\{v}" for k, v in fields.items())
        result["weapons/mp/" + key] = body.encode("ascii")
    return result
