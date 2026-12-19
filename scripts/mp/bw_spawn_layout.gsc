// Use the original spawn objects so all native checks for visibility, recent
// damage, care packages, occupancy and distance still apply to every player.
// A revision without the measured anchor is left untouched.
findSpot( group, source )
{
	foreach ( point in getentarray( group, "classname" ) )
	{
		if ( distancesquared( point.origin, source ) < 4 )
			return point;
	}
	return undefined;
}

adjust( group, source, destination )
{
	point = findSpot( group, source );
	if ( !isdefined( point ) )
		return;

	point.origin = destination;
	level.bw_adjusted_spawns++;
}

// The original FFA picker already accepts extra spawns. Only use measured,
// separated alternatives from inactive modes on the same map.
allowExtra( group, source )
{
	point = findSpot( group, source );
	if ( !isdefined( point ) )
		return;

	if ( !isdefined( level.extraspawnpoints ) )
		level.extraspawnpoints = [];
	if ( !isdefined( level.extraspawnpoints[ "mp_dm_spawn" ] ) )
		level.extraspawnpoints[ "mp_dm_spawn" ] = [];

	options = level.extraspawnpoints[ "mp_dm_spawn" ];
	foreach ( other in options )
	{
		if ( distancesquared( point.origin, other.origin ) < 96 * 96 )
			return;
	}
	options[ options.size ] = point;
	level.extraspawnpoints[ "mp_dm_spawn" ] = options;
	level.bw_added_spawns++;
}

init()
{
	level.bw_adjusted_spawns = 0;
	level.bw_added_spawns = 0;
	mode = getdvar( "g_gametype" );
	switch ( getdvar( "mapname" ) )
	{
		case "mp_abandon":
			adjust( "mp_tdm_spawn_allies_start", ( 636, -1883, -62 ), ( 612, -1835, -53 ) );
			break;

		case "mp_backlot":
			adjust( "mp_dm_spawn", ( -790, -1055, 92 ), ( -790, -983, 75 ) );
			adjust( "mp_dom_spawn", ( -782, -1043, 92 ), ( -806, -995, 75 ) );
			adjust( "mp_tdm_spawn", ( -790, -1051, 92 ), ( -814, -955, 74 ) );
			break;

		case "mp_bloc":
			adjust( "mp_ctf_spawn_allies", ( 952, -6912, 40 ), ( 928, -6888, 42 ) );
			adjust( "mp_ctf_spawn_axis", ( 952, -6912, 40 ), ( 928, -6888, 42 ) );
			adjust( "mp_dd_spawn_defender_a", ( 80, -4512, 184 ), ( 128, -4536, 159 ) );
			adjust( "mp_dm_spawn", ( 952, -6912, 40 ), ( 928, -6888, 42 ) );
			adjust( "mp_dom_spawn", ( 952, -6912, 40 ), ( 928, -6888, 42 ) );
			adjust( "mp_sab_spawn_allies", ( 952, -6912, 40 ), ( 928, -6888, 42 ) );
			adjust( "mp_sab_spawn_axis", ( 952, -6912, 40 ), ( 928, -6888, 42 ) );
			adjust( "mp_tdm_spawn", ( 952, -6912, 40 ), ( 928, -6888, 42 ) );
			break;

		case "mp_bloc_sh":
			adjust( "mp_ctf_spawn_allies", ( 952, -6912, 40 ), ( 928, -6888, 42 ) );
			adjust( "mp_ctf_spawn_axis", ( 952, -6912, 40 ), ( 928, -6888, 42 ) );
			adjust( "mp_dd_spawn_defender_a", ( 80, -4512, 184 ), ( 128, -4536, 159 ) );
			adjust( "mp_dm_spawn", ( 952, -6912, 40 ), ( 928, -6888, 42 ) );
			adjust( "mp_dom_spawn", ( 952, -6912, 40 ), ( 928, -6888, 42 ) );
			adjust( "mp_sab_spawn_allies", ( 952, -6912, 40 ), ( 928, -6888, 42 ) );
			adjust( "mp_sab_spawn_axis", ( 952, -6912, 40 ), ( 928, -6888, 42 ) );
			adjust( "mp_tdm_spawn", ( 952, -6912, 40 ), ( 928, -6888, 42 ) );
			break;

		case "mp_bo2plaza":
			adjust( "mp_tdm_spawn", ( -1376, 831, -90 ), ( -1376, 807, -77 ) );
			break;

		case "mp_bog_sh":
			if ( mode == "dm" )
			{
				allowExtra( "mp_dd_spawn_defender_start", ( 2366, -256, 2 ) );
				allowExtra( "mp_sab_spawn_axis", ( 2392, 1002, 8 ) );
				allowExtra( "mp_sd_spawn_attacker", ( 6192, 784, 48 ) );
			}
			break;

		case "mp_boneyard":
			if ( mode == "dm" )
			{
				allowExtra( "mp_ctf_spawn_allies", ( -1568, -108, -112 ) );
				allowExtra( "mp_ctf_spawn_allies", ( -1328, 812, -112 ) );
				allowExtra( "mp_ctf_spawn_axis", ( 2300, 340, -126 ) );
				allowExtra( "mp_dd_spawn_attacker", ( 2336, 648, -126 ) );
				allowExtra( "mp_dd_spawn_defender", ( -1308, 448, -112 ) );
				allowExtra( "mp_dd_spawn_defender", ( -644, -652, -112 ) );
				allowExtra( "mp_dom_spawn_allies_start", ( -1572, -336, -120 ) );
				allowExtra( "mp_sd_spawn_defender", ( -1704, 488, -124 ) );
				allowExtra( "mp_tdm_spawn_axis_start", ( 1846, -248, -160 ) );
			}
			break;

		case "mp_box_hjacked":
			adjust( "mp_dm_spawn", ( 2320, 366, 512 ), ( 2296, 390, 519 ) );
			break;

		case "mp_bravo":
			adjust( "mp_ctf_spawn_axis", ( -539, 742, 932 ), ( -539, 694, 937 ) );
			adjust( "mp_dd_spawn_defender", ( -538, 744, 934 ), ( -538, 696, 933 ) );
			break;

		case "mp_brecourt":
			adjust( "mp_sab_spawn_allies", ( -1174, -2540, 90 ), ( -1261, -2553, -1 ) );
			break;

		case "mp_carentan":
			adjust( "mp_dm_spawn", ( 746, 1812, -142 ), ( 698, 1884, -134 ) );
			adjust( "mp_dm_spawn", ( 949, 702, 10 ), ( 949, 750, 11 ) );
			adjust( "mp_dom_spawn", ( -177, 1858, 20 ), ( -201, 1834, 14 ) );
			adjust( "mp_tdm_spawn", ( 746, 1812, -142 ), ( 698, 1884, -134 ) );
			break;

		case "mp_cargoship":
			if ( mode == "dm" )
			{
				allowExtra( "mp_ctf_spawn_allies", ( 2956, 274, 194 ) );
				allowExtra( "mp_ctf_spawn_allies", ( 3238, -304, 200 ) );
				allowExtra( "mp_ctf_spawn_allies_start", ( 3424, 128, 184 ) );
				allowExtra( "mp_dd_spawn_defender_a", ( -324, 536, 44 ) );
				allowExtra( "mp_dd_spawn_defender_a", ( -306, -536, 44 ) );
				allowExtra( "mp_dd_spawn_defender_a", ( 62, -360, 44 ) );
				allowExtra( "mp_dd_spawn_defender_b", ( -2421, 424, 92 ) );
				allowExtra( "mp_dd_spawn_defender_b", ( -2405, -424, 92 ) );
				allowExtra( "mp_dd_spawn_defender_start", ( -1592, -108, 52 ) );
				allowExtra( "mp_dd_spawn_defender_start", ( -1592, 286, 52 ) );
				allowExtra( "mp_dom_spawn", ( 656, 544, 32 ) );
				allowExtra( "mp_dom_spawn", ( 3228, 292, 212 ) );
			}
			break;

		case "mp_cargoship_sh":
			if ( mode == "dm" )
			{
				allowExtra( "mp_ctf_spawn_allies", ( 2956, 274, 194 ) );
				allowExtra( "mp_ctf_spawn_allies", ( 3238, -304, 200 ) );
				allowExtra( "mp_ctf_spawn_allies_start", ( 3424, 128, 184 ) );
				allowExtra( "mp_dd_spawn_attacker_start", ( 3436, -160, 196 ) );
				allowExtra( "mp_dd_spawn_defender_start", ( -2824, 350, 84 ) );
				allowExtra( "mp_dd_spawn_defender_start", ( -2822, -342, 68 ) );
				allowExtra( "mp_dom_spawn", ( -312, 544, 32 ) );
				allowExtra( "mp_dom_spawn", ( -296, -544, 32 ) );
				allowExtra( "mp_dom_spawn", ( 656, 544, 32 ) );
				allowExtra( "mp_dom_spawn", ( 3228, 292, 212 ) );
			}
			break;

		case "mp_checkpoint":
			adjust( "mp_ctf_spawn_allies", ( -640, -107, 32 ), ( -664, -11, 19 ) );
			adjust( "mp_ctf_spawn_axis_start", ( 439, -2946, 52 ), ( 463, -2946, 43 ) );
			adjust( "mp_dom_spawn_axis_start", ( 447, -2938, 44 ), ( 471, -2938, 36 ) );
			adjust( "mp_sab_spawn_axis_start", ( 445, -2940, 46 ), ( 469, -2940, 38 ) );
			adjust( "mp_tdm_spawn_axis_start", ( 449, -2936, 42 ), ( 473, -2936, 34 ) );
			break;

		case "mp_citystreets":
			adjust( "mp_ctf_spawn_axis", ( 2120, -520, -88 ), ( 2228, -462, -86 ) );
			adjust( "mp_ctf_spawn_axis", ( 3696, -648, 16 ), ( 3720, -648, 7 ) );
			adjust( "mp_ctf_spawn_axis", ( 4048, -1800, 32 ), ( 4048, -1728, -17 ) );
			adjust( "mp_dm_spawn", ( 2118, -518, -84 ), ( 2228, -462, -86 ) );
			adjust( "mp_dom_spawn", ( 2122, -520, -76 ), ( 2228, -462, -86 ) );
			adjust( "mp_sab_spawn_axis", ( 2120, -520, -88 ), ( 2228, -462, -86 ) );
			adjust( "mp_sab_spawn_axis", ( 3696, -648, 16 ), ( 3720, -648, 7 ) );
			adjust( "mp_sab_spawn_axis", ( 4048, -1800, 32 ), ( 4048, -1728, -17 ) );
			adjust( "mp_tdm_spawn", ( 2118, -518, -92 ), ( 2228, -462, -86 ) );
			break;

		case "mp_complex":
			adjust( "mp_ctf_spawn_allies", ( -2208, -2116, 684 ), ( -2184, -2116, 691 ) );
			adjust( "mp_dm_spawn", ( -1559, -2994, 672 ), ( -1559, -3042, 683 ) );
			break;

		case "mp_countdown":
			adjust( "mp_ctf_spawn_allies", ( 2184, 416, 12 ), ( 2184, 320, -13 ) );
			adjust( "mp_dm_spawn", ( 2184, 416, 4 ), ( 2184, 320, -13 ) );
			adjust( "mp_dom_spawn", ( 2184, 416, -4 ), ( 2184, 320, -13 ) );
			adjust( "mp_sab_spawn_allies", ( 2184, 416, 20 ), ( 2160, 416, 50 ) );
			adjust( "mp_tdm_spawn", ( 2184, 416, 28 ), ( 2160, 416, 50 ) );
			break;

		case "mp_dome":
			adjust( "mp_ctf_spawn_allies", ( 627, 836, -302 ), ( 651, 884, -305 ) );
			adjust( "mp_dom_spawn_axis_start", ( -218, 1847, -278 ), ( -188, 1877, -282 ) );
			adjust( "mp_dom_spawn_axis_start", ( -207, 1749, -278 ), ( -147, 1809, -282 ) );
			adjust( "mp_dom_spawn_axis_start", ( -144, 1691, -278 ), ( -114, 1721, -282 ) );
			adjust( "mp_sab_spawn_allies", ( 629, 840, -303 ), ( 653, 864, -304 ) );
			adjust( "mp_tdm_spawn_allies_start", ( -286, 1794, -281 ), ( -346, 1824, -281 ) );
			adjust( "mp_tdm_spawn_allies_start", ( -234, 1787, -281 ), ( -174, 1877, -282 ) );
			adjust( "mp_tdm_spawn_allies_start", ( -216, 1723, -285 ), ( -156, 1813, -282 ) );
			adjust( "mp_tdm_spawn_allies_start", ( -194, 1680, -285 ), ( -104, 1710, -282 ) );
			adjust( "mp_tdm_spawn_allies_start", ( -140, 1733, -285 ), ( -80, 1763, -282 ) );
			adjust( "mp_tdm_spawn_allies_start", ( -133, 1640, -285 ), ( -73, 1640, -282 ) );
			if ( mode == "dm" )
			{
				allowExtra( "mp_ctf_spawn_allies", ( 600, 1636, -234 ) );
				allowExtra( "mp_ctf_spawn_allies", ( 651, 884, -305 ) );
				allowExtra( "mp_ctf_spawn_allies_start", ( 714, 2471, -228 ) );
				allowExtra( "mp_ctf_spawn_axis", ( 1437, 200, -348 ) );
				allowExtra( "mp_dom_spawn_axis_start", ( -422, 1764, -278 ) );
				allowExtra( "mp_tdm_spawn_allies_start", ( -174, 1877, -282 ) );
				allowExtra( "mp_tdm_spawn_axis_start", ( 1080, -458, -378 ) );
			}
			break;

		case "mp_estate":
			adjust( "mp_ctf_spawn_axis_start", ( 1118, 1777, 155 ), ( 1148, 1807, 153 ) );
			adjust( "mp_sab_spawn_axis_start", ( 1118, 1769, 155 ), ( 1148, 1769, 155 ) );
			break;

		case "mp_estate_tropical":
			adjust( "mp_ctf_spawn_axis_start", ( 1118, 1777, 155 ), ( 1148, 1807, 153 ) );
			adjust( "mp_sab_spawn_axis_start", ( 1118, 1769, 155 ), ( 1148, 1769, 155 ) );
			break;

		case "mp_fav_tropical":
			adjust( "mp_sab_spawn_axis", ( 489, 377, 36 ), ( 441, 377, 12 ) );
			break;

		case "mp_favela":
			adjust( "mp_sab_spawn_axis", ( 489, 377, 36 ), ( 441, 377, 12 ) );
			break;

		case "mp_firingrange":
			adjust( "mp_dom_spawn_flag_c", ( -36, 1392, -12 ), ( 36, 1488, -45 ) );
			adjust( "mp_sab_spawn_axis", ( -26, 1385, -20 ), ( -50, 1313, -43 ) );
			if ( mode == "dm" )
			{
				allowExtra( "mp_ctf_spawn_allies", ( -782, -133, -80 ) );
				allowExtra( "mp_ctf_spawn_allies", ( 43, 310, -5 ) );
				allowExtra( "mp_ctf_spawn_allies", ( 311, -39, -80 ) );
				allowExtra( "mp_ctf_spawn_allies", ( 852, 16, -69 ) );
				allowExtra( "mp_ctf_spawn_axis", ( -332, 2389, -18 ) );
				allowExtra( "mp_ctf_spawn_axis", ( 440, 2256, 29 ) );
				allowExtra( "mp_ctf_spawn_axis", ( 989, 1436, -12 ) );
				allowExtra( "mp_ctf_spawn_axis", ( 1310, 1528, -10 ) );
				allowExtra( "mp_dd_spawn_defender_start", ( 1680, 2148, -1 ) );
				allowExtra( "mp_dom_spawn", ( -289, 251, -49 ) );
				allowExtra( "mp_dom_spawn_flag_c", ( 36, 1488, -45 ) );
				allowExtra( "mp_sab_spawn_axis", ( -1068, 1746, -20 ) );
			}
			break;

		case "mp_fuel2":
			adjust( "mp_dd_spawn_attacker_start", ( -152, -2776, -196 ), ( -224, -2776, -218 ) );
			break;

		case "mp_highrise":
			adjust( "mp_ctf_spawn_allies", ( -1560, 5184, 2776 ), ( -1608, 5184, 2786 ) );
			adjust( "mp_sab_spawn_allies", ( -1560, 5184, 2776 ), ( -1608, 5184, 2786 ) );
			break;

		case "mp_invasion":
			adjust( "mp_ctf_spawn_allies", ( -470, -3706, 309 ), ( -542, -3754, 285 ) );
			adjust( "mp_dm_spawn", ( -468, -3714, 308 ), ( -540, -3762, 283 ) );
			adjust( "mp_sab_spawn_allies", ( -470, -3698, 309 ), ( -446, -3674, 286 ) );
			adjust( "mp_tdm_spawn", ( -468, -3712, 308 ), ( -564, -3712, 284 ) );
			break;

		case "mp_killhouse":
			adjust( "mp_dd_spawn_defender", ( 2998, -762, 52 ), ( 3046, -738, 15 ) );
			if ( mode == "dm" )
			{
				allowExtra( "mp_ctf_spawn_axis", ( 3500, 838, 40 ) );
				allowExtra( "mp_dd_spawn_attacker_start", ( 4058, 1212, 52 ) );
				allowExtra( "mp_dd_spawn_defender", ( 2998, -1074, 52 ) );
				allowExtra( "mp_dd_spawn_defender_start", ( 4168, -1034, 52 ) );
				allowExtra( "mp_dom_spawn", ( 3862, -589, 40 ) );
			}
			break;

		case "mp_nightshift":
			adjust( "mp_dd_spawn_attacker", ( -100, 684, 20 ), ( -100, 612, 19 ) );
			adjust( "mp_dm_spawn", ( -96, 688, 20 ), ( -120, 616, 19 ) );
			adjust( "mp_tdm_spawn", ( -96, 688, 16 ), ( -120, 616, 19 ) );
			break;

		case "mp_nuked":
			adjust( "mp_ctf_spawn_axis", ( -648, 279, -20 ), ( -648, 327, -32 ) );
			adjust( "mp_dd_spawn_attacker", ( -995, 495, -20 ), ( -995, 471, -46 ) );
			adjust( "mp_dm_spawn", ( -645, 279, -20 ), ( -645, 327, -31 ) );
			adjust( "mp_dom_spawn", ( -648, 280, -20 ), ( -648, 328, -33 ) );
			adjust( "mp_dom_spawn", ( 791, 449, -20 ), ( 671, 329, -25 ) );
			adjust( "mp_tdm_spawn", ( -995, 495, -20 ), ( -995, 471, -46 ) );
			adjust( "mp_tdm_spawn", ( -648, 279, -20 ), ( -648, 327, -32 ) );
			if ( mode == "dm" )
			{
				allowExtra( "mp_ctf_spawn_allies_start", ( 1842, 143, -28 ) );
				allowExtra( "mp_dom_spawn", ( -250, 582, -28 ) );
				allowExtra( "mp_dom_spawn_allies_start", ( 1360, 633, -21 ) );
				allowExtra( "mp_dom_spawn_axis_start", ( -1432, 1012, -24 ) );
				allowExtra( "mp_sab_spawn_allies", ( 1105, 1035, -20 ) );
				allowExtra( "mp_tdm_spawn_allies_start", ( 1748, 361, -28 ) );
				allowExtra( "mp_tdm_spawn_axis_start", ( -1712, 346, -24 ) );
			}
			break;

		case "mp_overgrown":
			adjust( "mp_ctf_spawn_allies", ( -832, -3712, -80 ), ( -832, -3664, -98 ) );
			adjust( "mp_dm_spawn", ( -830, -3714, -106 ), ( -758, -3666, -98 ) );
			adjust( "mp_dm_spawn", ( -504, -2216, -128 ), ( -552, -2288, -126 ) );
			adjust( "mp_dom_spawn", ( -830, -3714, -106 ), ( -758, -3666, -98 ) );
			adjust( "mp_dom_spawn", ( -504, -2216, -128 ), ( -552, -2288, -126 ) );
			adjust( "mp_sab_spawn_allies", ( -832, -3712, -80 ), ( -832, -3664, -98 ) );
			adjust( "mp_tdm_spawn", ( -830, -3714, -106 ), ( -758, -3666, -98 ) );
			adjust( "mp_tdm_spawn", ( -504, -2216, -128 ), ( -552, -2288, -126 ) );
			adjust( "mp_dm_spawn", ( 1124, -4080, -112 ), ( 1124, -4152, -110 ) );
			adjust( "mp_dom_spawn", ( 1124, -4080, -112 ), ( 1124, -4152, -110 ) );
			adjust( "mp_tdm_spawn", ( 1124, -4080, -112 ), ( 1124, -4152, -110 ) );
			break;

		case "mp_paris":
			adjust( "mp_ctf_spawn_axis", ( -1606, 353, 71 ), ( -1606, 329, 79 ) );
			adjust( "mp_dd_spawn_attacker", ( -1608, 353, 69 ), ( -1608, 329, 79 ) );
			break;

		case "mp_pipeline":
			adjust( "mp_tdm_spawn", ( -857, 1291, 26 ), ( -857, 1251, 8 ) );
			break;

		case "mp_plaza2":
			adjust( "mp_sab_spawn_axis", ( 952, -1008, 654 ), ( 928, -1032, 669 ) );
			break;

		case "mp_quarry":
			adjust( "mp_ctf_spawn_allies", ( -4492, 768, -184 ), ( -4540, 840, -181 ) );
			adjust( "mp_dm_spawn", ( -4492, 768, -184 ), ( -4540, 840, -181 ) );
			adjust( "mp_dom_spawn", ( -4492, 768, -184 ), ( -4540, 840, -181 ) );
			adjust( "mp_sab_spawn_allies", ( -4492, 768, -184 ), ( -4540, 840, -181 ) );
			adjust( "mp_tdm_spawn", ( -4492, 768, -184 ), ( -4540, 840, -181 ) );
			adjust( "mp_ctf_spawn_allies", ( -3844, -72, -128 ), ( -3868, -72, -126 ) );
			adjust( "mp_dm_spawn", ( -3844, -72, -128 ), ( -3868, -72, -126 ) );
			adjust( "mp_dom_spawn", ( -3844, -72, -128 ), ( -3868, -72, -126 ) );
			adjust( "mp_sab_spawn_allies", ( -3844, -72, -128 ), ( -3868, -72, -126 ) );
			adjust( "mp_tdm_spawn", ( -3844, -72, -128 ), ( -3868, -72, -126 ) );
			break;

		case "mp_rust":
			if ( mode == "dm" )
			{
				allowExtra( "mp_ctf_spawn_axis", ( 826, 1357, -217 ) );
				allowExtra( "mp_dd_spawn_attacker", ( -426, 15, -212 ) );
				allowExtra( "mp_dd_spawn_defender", ( -200, 1768, -236 ) );
				allowExtra( "mp_sab_spawn_allies_start", ( -428, 254, -214 ) );
				allowExtra( "mp_sab_spawn_axis_start", ( 1552, 1440, -234 ) );
				allowExtra( "mp_sd_spawn_attacker", ( 256, -184, -224 ) );
				allowExtra( "mp_sd_spawn_defender", ( 1370, 1151, -222 ) );
				allowExtra( "mp_tdm_spawn", ( -193, -208, -206 ) );
				allowExtra( "mp_tdm_spawn", ( 1188, 1772, -216 ) );
			}
			break;

		case "mp_shipment":
			adjust( "mp_ctf_spawn_axis_start", ( 684, 384, 260 ), ( 708, 384, 203 ) );
			adjust( "mp_sd_spawn_defender", ( 681, 385, 258 ), ( 657, 337, 203 ) );
			if ( mode == "dm" )
			{
				allowExtra( "mp_ctf_spawn_allies_start", ( -484, -502, 262 ) );
				allowExtra( "mp_sd_spawn_attacker", ( -589, -216, 243 ) );
				allowExtra( "mp_sd_spawn_defender", ( 590, 729, 256 ) );
				allowExtra( "mp_tdm_spawn_axis_start", ( 462, 626, 250 ) );
			}
			break;

		case "mp_shipment_long":
			adjust( "mp_ctf_spawn_axis", ( -80, 608, 240 ), ( -56, 704, 211 ) );
			adjust( "mp_ctf_spawn_axis", ( 144, 708, 240 ), ( 120, 660, 211 ) );
			adjust( "mp_dd_spawn_attacker", ( -614, 160, 219 ), ( -518, 160, 202 ) );
			adjust( "mp_dd_spawn_attacker", ( -96, -492, 221 ), ( -72, -564, 211 ) );
			adjust( "mp_dd_spawn_defender", ( 134, 706, 240 ), ( 134, 658, 211 ) );
			adjust( "mp_dd_spawn_defender", ( 397, 734, 220 ), ( 397, 710, 203 ) );
			adjust( "mp_dd_spawn_defender", ( 676, 10, 221 ), ( 676, -62, 205 ) );
			adjust( "mp_sab_spawn_axis", ( -64, 612, 240 ), ( -146, 630, 211 ) );
			adjust( "mp_sab_spawn_axis", ( 150, 720, 240 ), ( 102, 672, 211 ) );
			adjust( "mp_tdm_spawn_axis", ( -64, 610, 212 ), ( -146, 630, 211 ) );
			adjust( "mp_tdm_spawn_axis", ( 160, 714, 212 ), ( 112, 666, 211 ) );
			adjust( "mp_tdm_spawn_axis_start", ( 670, 386, 250 ), ( 640, 446, 233 ) );
			adjust( "mp_tdm_spawn_allies", ( -164, -458, 212 ), ( -176, -464, 204 ) );
			if ( mode == "dm" )
			{
				allowExtra( "mp_cha_spawn_allies_start", ( -2182, 81, 200 ) );
				allowExtra( "mp_cha_spawn_axis_start", ( 2136, 97, 200 ) );
				allowExtra( "mp_dom_spawn", ( -1390, -316, 242 ) );
				allowExtra( "mp_dom_spawn", ( 554, 191, 364 ) );
				allowExtra( "mp_dom_spawn", ( 1365, -316, 242 ) );
				allowExtra( "mp_dom_spawn", ( 1417, -606, 242 ) );
				allowExtra( "mp_tdm_spawn", ( -2165, -487, 200 ) );
				allowExtra( "mp_tdm_spawn", ( -2165, 433, 200 ) );
				allowExtra( "mp_tdm_spawn", ( -996, -415, 220 ) );
				allowExtra( "mp_tdm_spawn", ( 982, -415, 220 ) );
				allowExtra( "mp_tdm_spawn", ( 2112, -487, 200 ) );
				allowExtra( "mp_tdm_spawn_axis", ( 112, 666, 211 ) );
			}
			break;

		case "mp_showdown":
			adjust( "mp_ctf_spawn_allies", ( 604, -418, 44 ), ( 556, -418, 27 ) );
			adjust( "mp_dm_spawn", ( 604, -418, 36 ), ( 556, -418, 27 ) );
			adjust( "mp_dom_spawn", ( 604, -418, 28 ), ( 556, -418, 27 ) );
			adjust( "mp_sab_spawn_allies", ( 604, -418, 52 ), ( 556, -418, 27 ) );
			adjust( "mp_tdm_spawn", ( 604, -418, 60 ), ( 556, -418, 27 ) );
			break;

		case "mp_terminal":
			adjust( "mp_ctf_spawn_axis", ( 2086, 6313, 208 ), ( 2086, 6241, 203 ) );
			adjust( "mp_dd_spawn_attacker", ( 1756, 6308, 212 ), ( 1756, 6236, 203 ) );
			adjust( "mp_dm_spawn", ( 2086, 6313, 208 ), ( 2086, 6241, 203 ) );
			adjust( "mp_dom_spawn", ( 2086, 6307, 212 ), ( 2086, 6235, 203 ) );
			adjust( "mp_sab_spawn_axis", ( 2086, 6313, 208 ), ( 2086, 6241, 203 ) );
			adjust( "mp_tdm_spawn", ( 2086, 6313, 208 ), ( 2086, 6241, 203 ) );
			break;
	}
}
