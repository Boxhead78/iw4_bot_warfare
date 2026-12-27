// UI material shaders for IW4's unlit menu pass.
// Phase in turns, UTC in hours, current backbuffer aspect, lobby displacement.
float4 clockAndLens : register(c160);
sampler2D surface : register(s0);

float stripe(float d, float halfWidth, float feather)
{
    return 1.0 - smoothstep(halfWidth, halfWidth + feather, abs(d));
}

float4 start(float2 uv : TEXCOORD0) : COLOR0
{
    // Keep the entire height. Protect the lead operator and the native left menu.
    float aspect = clockAndLens.z;
    float portrait = 1.0 - smoothstep(1.33,1.69,aspect);
    float scale = 1.0 + portrait*.318;
    float extent = aspect * (812.0 / 1935.0)*scale;
    float2 plate = float2(uv.x*extent + lerp(.665,1.0,step(1.0,extent))*(1.0-extent), (uv.y-.173*portrait)*scale);
    float3 ink = tex2D(surface, saturate(plate)).rgb;
    float edge = smoothstep(-.02,.05,plate.x);
    edge *= lerp(1.,smoothstep(-.01,.066,plate.y)*(1.-smoothstep(.88,1.,plate.y)),portrait);
    edge *= 1.-.49*portrait*(1.-smoothstep(.45,.63,uv.x*aspect));
    float shade = lerp(0.57, 1.0, smoothstep(0.14, 0.405, uv.x * aspect));
    return float4(lerp(float3(0.010,0.011,0.012), ink, edge) * shade,1.0);
}

float honeycomb(float2 pos)
{
    float2 period = float2(1.7320508, 1.0);
    float2 a = abs(frac(pos / period) - 0.5) * period;
    float2 b = abs(frac(pos / period + 0.5) - 0.5) * period;
    float2 c = dot(a,a) < dot(b,b) ? a : b;
    return max(dot(c,float2(0.8660254, 0.5)), c.y);
}

float crossmark(float2 p, float arm, float width)
{
    float2 q = abs(p);
    return stripe(min(q.x,q.y),width,width*1.6) * stripe(max(q.x,q.y),0.002,arm);
}

float3 backdrop(float2 uv, float aspect, float t)
{
    float2 light = (uv - float2(0.838,0.324))*float2(1.45,1.66);
    float halo = exp2(-4.4*dot(light,light));
    float2 pos = (uv - float2(.8,.3)) * float2(aspect,1.0);
    float hex = honeycomb(float2(pos.x - pos.y*.41,pos.y)*39.0);
    float3 paper = float3(.056,.055,.057) + halo * (.105 - .020 * smoothstep(.42,.50,hex));
    // Crosses receding in perspective below the party list.
    float horizon = uv.y - .67;
    float2 pane = float2((uv.x-.52)*aspect,1.0) / max(horizon,.075);
    float2 coords = float2(pane.x*2.7 + pane.y*0.50,pane.y*5.2);
    float2 q = frac(coords+.5)-.5;
    float2 grid = q * float2(1.,.51);
    float pad = exp2(-18.0*abs(uv.y-.89)*abs(uv.y-.89)) * smoothstep(.08,.205,horizon);
    float hot = step(.885, frac(dot(floor(coords+.5),float2(.3279,.149))));
    float3 fleck = lerp(float3(.092,.091,.087),float3(.39,.15,.022),hot);
    paper += pad * fleck * (crossmark(grid,.117+.20*hot,.009)+hot*.35*exp2(-55*dot(grid,grid)));
    return paper;
}

// Smooth estimate only. A dim night floor keeps coast cities identifiable.
float awake(float localHours)
{
    float h = frac((localHours-3.0)/24.0)*24.0;
    float wake = smoothstep(1.5,6.6,h);
    float bed = 1.0 - smoothstep(17.5,23.7,h);
    return .025 + .975*wake*bed;
}

float4 orbit(float2 uv : TEXCOORD0) : COLOR0
{
    float t = clockAndLens.x;
    float aspect = clockAndLens.z;
    float radius = .468;
    float3 bg = backdrop(uv,aspect,t);
    float center = .263 + .19*smoothstep(1.58,2.4,aspect);
    center += (.374 + .21*smoothstep(1.6,2.4,aspect))*clockAndLens.w;
    float2 p = (uv*float2(aspect,1.) - float2(center,.641))/radius;
    float d = length(p);
    float z = sqrt(saturate(1.0-dot(p,p)));
    float2 dir = float2(.9877*p.x + .1564*p.y, .1564*p.x - .9877*p.y);
    float latitude = clamp(.93969*dir.y + .34202*z,-.999999,.999999);
    float view = .93969*z - .34202*dir.y;
    float2 ll = float2(atan2(dir.x,view+1e-6)*.159154943+.045-t,
                       .5-asin(latitude)*.31830989);
    float4 cell = tex2D(surface,float2(frac(ll.x),clamp(ll.y,.00025,.99975)));
    float signedCoast = (cell.r*255.-128.)/20.;
    float land = smoothstep(-.85,.85,signedCoast);
    float coast = exp2(-1.32*signedCoast*signedCoast);
    float activity = awake(clockAndLens.y + (cell.a*255.-128.)*.25);
    // Menu controls stay at the original MW2 safe-area anchors.
    float right = .550 + .083*smoothstep(1.33,2.4,aspect);
    float left = 1.-smoothstep(right-.012,right+.055,uv.x*aspect);
    float panel = 1.-smoothstep(.59,.68,uv.y);
    float hints = smoothstep(.79,.86,uv.y);
    float labels = left * max(panel,hints);
    activity *= 1.-.81*labels;
    float2 grid = (frac(ll * float2(466.,233.))-.5)*float2(max(.3,cos((ll.y-.5)*3.14159265)),1.);
    float dots = exp2(-23.*dot(grid,grid)) * smoothstep(.06,.68,z);
    float3 color = float3(.052,.050,.054) + land * float3(.033,.023,.022);
    float2 warm = p-float2(-.28,.32);
    color += float3(.096,.077,.055) * exp2(-1.93*dot(warm,warm)) * (1.-.56*land);
    color += dots * float3(.032,.030,.025);
    color += float3(.245,.224,.205) * (1.-.58*labels) * coast * (.72+.28*z);
    float shine = cell.b*(1.46 + .08*sin(t*150. + dot(ll,float2(612.,345.))));
    color += float3(1.,.55,.139) * shine * activity;
    color += float3(.42,.17,.036) * cell.g * activity;
    float edge = abs(d-1.0);
    float fringe = exp2(-edge*31.0);
    float3 rim = float3(.161,.155,.145) * (.78-.22*p.y);
    float3 planet = lerp(color,bg,smoothstep(.998,1.002,d));
    return float4(planet + rim*(.45*fringe+.42*stripe(edge,0.,.004)),1.0);
}
