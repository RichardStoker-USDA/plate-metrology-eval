"use strict";

const el = id => document.getElementById(id);
const put = (id, value) => { el(id).textContent = value; };
const svg = (parent, tag, attrs, content) => {
  const item = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs)) item.setAttribute(k, v);
  if (content !== undefined) item.textContent = content;
  parent.append(item);
  return item;
};
const f = (n, unit = "") => n.toFixed(1) + unit;
const pref = matchMedia("(prefers-color-scheme: dark)");
const root = document.documentElement;
let manual = false;
function theme(dark) {
  root.dataset.theme = dark ? "dark" : "light";
  el("theme").title = dark ? "Use light theme" : "Use dark theme";
  el("theme").setAttribute("aria-label", el("theme").title);
}
try {
  const stored = localStorage.getItem("plate-theme");
  manual = ["dark", "light"].includes(stored);
  theme(manual ? stored === "dark" : pref.matches);
} catch { theme(pref.matches); }
pref.addEventListener("change", e => { if (!manual) theme(e.matches); });
el("theme").onclick = () => {
  manual = true;
  theme(root.dataset.theme !== "dark");
  try { localStorage.setItem("plate-theme", root.dataset.theme); } catch { /* session only */ }
};

const experiments = {
  transfer: {
    title: "From fixed rig to handheld",
    context: "48 synthetic portions",
    question: "A tilted camera measures a longer path through the same portion. How much error does that add if the solver treats the path as height?",
    controls: ["Camera tilt", 0, 55, 1, 35, "°"],
    axes: ["Mean absolute error (g)", "Angle from vertical (°)"],
    keys: ["Handheld ray", "Fixed rig"],
    columns: ["Tilt (°)", "Handheld MAE (g)", "Rig MAE (g)"],
    method: "Each column has a 100 cm² footprint and a density of 1 g/mL. Mass ranges from 100 to 288 g in 4 g steps. Alternate +4 g and −4 g perturbations on both estimates. The tilted path equals vertical height divided by the cosine of the angle.",
    caution: "The fixed rig sees the vertical height. Projecting the tilted ray onto gravity recovers the same height in this ideal slab. Real meals add occlusion, uneven surfaces and uncertain density. The shaded gap isolates geometry.",
    result: ([x, hand, rig]) => [f(hand-rig, " g"), "Extra error at " + x + "°",
      "The handheld estimate misses by " + f(hand, " g") + " on average. The same portions measured vertically miss by " + f(rig, " g") + "."]
  },
  lids: {
    title: "What zero errors can hide",
    context: "Synthetic opaque-container trials",
    question: "A portion estimate through an opaque lid counts as a false accept. How much risk is consistent with a short run of tests?",
    controls: ["Independent lids", 20, 300, 5, 60, ""],
    group: ["False accepts", ["0", "1", "2"]],
    axes: ["False accept rate (%)", "Independent opaque trials"],
    keys: ["95% upper limit", "Observed rate"],
    columns: ["Trials", "Upper limit (%)", "Observed (%)"],
    method: "For k false accepts in n independent trials, take the 95th percentile of Beta(k + 1, n − k). With no errors the one-sided Clopper-Pearson limit simplifies to 1 − (0.05)^(1/n).",
    caution: "Count independent opaque scenes. A sweep of one lid does not create independent trials. Decide the acceptable error limit before measuring, and report visible-food performance separately.",
    result: ([n, limit, observed], group) => [f(limit, "%"), "One-sided 95% upper limit",
      group + " of " + n + " lids received an estimate (" + f(observed, "%") + "). The upper limit " + (limit <= 5 ? "is at or below" : "still exceeds") + " a hypothetical 5% tolerance."]
  },
  screening: {
    title: "When most tables are empty",
    context: "10,000 synthetic scenes",
    question: "A screen can classify most scenes correctly and still send many bare tables to the portion estimator. Change the share of empty scenes.",
    controls: ["Empty tables", 0, 99, 1, 98, "%"],
    axes: ["Share (%)", "Empty scenes (%)"],
    keys: ["Meal precision", "Overall accuracy"],
    columns: ["Empty (%)", "Precision (%)", "Accuracy (%)", "True positives", "False positives", "True negatives", "Missed meals"],
    method: "The screen detects 85% of meals and passes 1% of empty tables. Precision divides true meal detections by all scenes passed. Accuracy divides all correct decisions by all 10,000 scenes.",
    caution: "Declare meal prevalence and sample negative scenes from the intended setting. A meal-only test cannot measure the false positive rate on empty tables. Accuracy gives equal credit to every correctly rejected table.",
    result: ([,precision,,tp,fp,,fn]) => [f(precision, "%"), "Meals among passed scenes",
      "Of " + (tp+fp).toLocaleString("en-US") + " scenes sent for measurement, " + fp + " are empty. The screen also misses " + fn.toLocaleString("en-US") + " meals."]
  },
  intervals: {
    title: "Coverage has a width",
    context: "Synthetic split conformal intervals",
    question: "A wider interval can cover more portions. Compare the same coverage target on a plate and a bowl after a shift in bowl errors.",
    controls: ["Target coverage", 50, 99, 1, 90, "%"],
    group: ["Vessel", ["Bowl", "Plate"]],
    axes: ["Coverage (%)", "Full interval width (g)"],
    keys: ["Held-out coverage", "Target"],
    columns: ["Width (g)", "Coverage (%)", "Target (%)", "Covered of 60"],
    method: "Calibrate each vessel separately using 99 independent residuals. At target q, take rank ⌈100 × q⌉. Center a symmetric interval of twice that radius on each prediction. Count hits on 60 separate examples per vessel.",
    caution: "Plate calibration errors run from 0.25 to 24.75 g. Bowl errors double. Test plate errors span 0.4 to 24 g in 0.4 g steps. Test bowls double those values and add 6 g. The shift breaks exchangeability, so nominal coverage need not hold.",
    result: ([width,coverage,target,hits], group) => [f(width, " g"), "Full interval width",
      group + " intervals cover " + hits + " of 60 portions (" + f(coverage, "%") + ") at a " + target + "% target. The radius is " + f(width/2, " g") + "."]
  },
  capture: {
    title: "The cost of a rejected capture",
    context: "100 synthetic attempts per method",
    question: "A method can look precise by declining difficult meals. Set the error of the fallback estimate and compare all four capture methods.",
    controls: ["Fallback error", 0, 120, 5, 60, " g"],
    axes: ["Mean absolute error (g)", "Capture method"],
    keys: ["All attempts", "Accepted only"],
    columns: ["Method", "Time (s)", "Accepted of 100", "All MAE (g)", "Accepted MAE (g)"],
    method: "Each method sees 100 portions of 200 g. Fixed hypothetical capture times, acceptance counts and accepted errors isolate one decision. Replace each rejection by an estimate with the error on the slider, then average absolute errors over all 100 attempts.",
    caution: "The four methods represent a single photo, two views, a phone sweep and a depth capture. Times and errors are assumptions. Compare the row for each time budget. A shared fallback does not imply identical rejected meals in a field study."
  }
};

let data, mode = "transfer", spec, points, selected, tableRows, plotBounds;
const dial = el("dial");
const group = el("group");
const plot = el("plot");
const captured = () => mode === "capture";

function sketch(value) {
  const s = el("drawing");
  s.replaceChildren();
  const path = (d, cls = "") => svg(s, "path", { d, class: cls });
  const ellipse = (cx,cy,rx,ry,cls="") => svg(s,"ellipse",{cx,cy,rx,ry,class:cls});
  if (mode === "transfer") {
    const angle = value * Math.PI / 180;
    const cx = 102 + 80*Math.sin(angle), cy = 97 - 80*Math.cos(angle);
    ellipse(102,92,80,15);
    ellipse(102,92,60,10,"aux");
    path("M46 91 V70 M158 91 V70 M46 70 Q102 50 158 70 Q102 90 46 70");
    path("M102 7 V96 M10 92 H200 M46 91 Q102 110 158 91","aux");
    path("M102 97 L"+cx+" "+cy,"bright");
    const ray = svg(s,"g",{transform:"translate("+cx+" "+cy+") rotate("+value+")"});
    svg(ray,"rect",{x:-13,y:-9,width:26,height:16,rx:3,fill:"var(--paper)"});
    svg(ray,"circle",{cx:0,cy:-1,r:4});
    path("M102 49 A48 48 0 0 1 "+(102+48*Math.sin(angle))+" "+(97-48*Math.cos(angle)),"bright");
    svg(s,"text",{x:69,y:28},value+"°");
  } else if (mode==="lids") {
    ellipse(113,39,74,19);
    path("M39 39v9q74 41 148 0v-9 M44 52l8 34q62 32 122 0l8-34 M97 21q16-25 32 0","aux");
    path("M113 0v34m-6-7 12 12m-12 0 12-12","bright");
  } else if (mode==="screening") {
    for(let i=0;i<100;i++) {
      const x=17+(i%20)*10,y=28+Math.floor(i/20)*14;
      ellipse(x,y,3,3,i<value?"aux":"bright");
    }
  } else if (mode==="intervals") {
    [80,114,95,126,83].forEach((x,i)=>{
      const radius=value*(group.value==="Bowl"?.67:.4),y=16+i*20;
      path("M"+(x-radius)+" "+y+"h"+(2*radius),"aux");
      ellipse(x,y,3,3);
    });
    path("M108 6v102","bright");
  } else {
    ellipse(110,80,62,19); ellipse(110,80,48,13,"aux");
    path("M17 65Q106 -35 207 65","aux");
    for(const [x,y] of [[26,56],[68,26],[113,15],[158,28],[199,58]]) {
      ellipse(x,y,5,5);path("M"+x+" "+(y+6)+"L110 80","bright");
    }
  }
}

function draw() {
  if (!points) return;
  const w = plot.clientWidth, h = plot.clientHeight;
  if (w < 100) return;
  const left = 36, right = w-23, top = 22, bottom = h-30;
  const last = points.length-1;
  const at = i => left + (right-left)*(captured() ? (i+.5)/points.length : i/last);
  const peak = Math.max(...points.flatMap(p => p.slice(1,3)));
  const steps = [1,2,4,5,10,15,20,25,30,40,50,60];
  const step = steps.find(x => x*5 >= peak);
  const y = v => bottom-(bottom-top)*v/(step*5);
  plotBounds = {left,right,last};
  plot.replaceChildren();
  plot.setAttribute("viewBox","0 0 "+w+" "+h);
  svg(plot,"title",{id:"plotTitle"},spec.title);
  svg(plot,"desc",{id:"plotDesc"},spec.axes.join(" by ")+". "+el("finding").textContent+" Full values below.");
  const line = (x1,y1,x2,y2,cls) => svg(plot,"line",{x1,y1,x2,y2,class:cls});
  const label = (x,y,text,anchor="middle",cls="") => svg(plot,"text",{x,y,"text-anchor":anchor,class:cls},text);
  for(let k=0;k<=5;k++) {
    line(left,y(k*step),right,y(k*step),k?"grid":"base");
    label(left-9,y(k*step)+4,k*step,"end");
  }
  if (captured()) {
    points.forEach(([name,a,b],i)=>{
      label(at(i),bottom+20,(w<400 && i===1)?"Pair":name);
      line(at(i),y(a),at(i),y(b),"base");
      svg(plot,"rect",{x:at(i)-5,y:y(b)-5,width:10,height:10,class:"second"});
      svg(plot,"circle",{cx:at(i),cy:y(a),r:5.5,class:"point"});
      label(at(i),Math.min(y(a),y(b))-12,f(a),"middle","label");
    });
    return;
  }
  const stride = {
    transfer: w<470 ? 15 : 10, lids: w<470 ? 14 : 8,
    screening: w<470 ? 25 : 20, intervals: w<470 ? 15 : 10
  }[mode];
  const ticks=[0];
  for (let i=stride;i<last;i+=stride) if(at(last)-at(i)>38) ticks.push(i);
  ticks.push(last);
  for (const i of ticks) {
    line(at(i),bottom,at(i),bottom+5,"base");
    label(at(i),bottom+21,points[i][0]);
  }
  const coords = j => points.map((p,i)=>at(i)+","+y(p[j]));
  if (mode==="transfer") svg(plot,"polygon",{points:[...coords(1),...coords(2).reverse()].join(" "),class:"area"});
  for (const col of [2,1]) {
    svg(plot,"polyline",{points:coords(col).join(" "),class:col===1?"series":"ref"});
  }
  const [,a,b] = points[selected], px=at(selected);
  line(px,top-4,px,bottom,"guide");
  svg(plot,"rect",{x:px-4.5,y:y(b)-4.5,width:9,height:9,class:"second"});
  svg(plot,"circle",{cx:px,cy:y(a),r:6,class:"point"});
  const rising = points[last][1]>points[0][1];
  const above = Math.min(y(a),y(b))>top+28 || Math.abs(y(a)-y(b))>35 && y(a)>top+28;
  const preferLeft = rising === above;
  const leftSide = px>right-72 || (px>left+72 && preferLeft);
  let textY = above ? y(a)-14 : y(a)+24;
  if(Math.abs(textY-y(b))<15) textY = above ? y(b)-14 : y(b)+24;
  label(px+(leftSide?-11:11),textY,f(a,spec.axes[0].includes("%")?"%":" g"),leftSide?"end":"start","label");
}

function grid() {
  const head = document.querySelector("thead"), body = document.querySelector("tbody");
  head.replaceChildren(); body.replaceChildren();
  const headings = head.insertRow();
  spec.columns.forEach(col=>{
    const th=document.createElement("th");
    th.scope="col"; th.textContent=col; headings.append(th);
  });
  tableRows.forEach((row,i)=>{
    const tr = body.insertRow();
    if(i===selected) tr.setAttribute("aria-current","true");
    row.forEach(v=>{tr.insertCell().textContent=typeof v==="number"?+v.toFixed(3):v;});
  });
  put("caption",spec.title + (spec.group?" · "+spec.group[0]+" "+group.value:"") + (captured()?" · Fallback "+dial.value+" g":"")+" · Synthetic values");
}

function update() {
  const value=Number(dial.value), [,min,,step,,unit]=spec.controls;
  put("reading",value+unit);
  dial.setAttribute("aria-valuetext",value+unit);
  let result;
  if(captured()) {
    selected=-1;
    tableRows=Object.entries(data.capture).map(([name,item])=>[name,item.seconds,item.accepted,...item.rows[value/step].slice(1)]);
    points=tableRows.map(([name,,,a,b])=>[name,a,b]);
    const best=tableRows.reduce((a,b)=>a[3]<=b[3]?a:b);
    const winners=tableRows.filter(r=>r[3]===best[3]);
    result=[f(best[3]," g"),"Lowest all-attempt MAE",winners.map(r=>r[0]+" ("+r[1]+" s, "+r[2]+" accepted)").join(" and ")+". Each method has 100 attempts. The fallback changes only the rejected cases."];
  } else {
    points=spec.group?data[mode][group.value]:data[mode];
    selected=(value-min)/step;
    tableRows=points;
    result=spec.result(points[selected], group.value);
  }
  ["headline","metric","finding"].forEach((id,i)=>put(id,result[i]));
  el("legend").replaceChildren();
  spec.keys.forEach((name,i)=>{
    const key=document.createElement("span");
    key.className="key";
    if (captured()) key.classList.add("symbol");
    key.textContent=name + (captured()?"":"  "+f(points[selected][i+1],spec.axes[0].includes("%")?"%":" g"));
    el("legend").append(key);
  });
  sketch(value); draw();
  if (el("table").open) grid();
}

function choose(name) {
  mode=name; spec=experiments[mode];
  document.querySelectorAll("nav button").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.mode===mode)));
  put("context",spec.context); put("heading",spec.title); put("question",spec.question);
  put("explain",spec.method); put("caution",spec.caution);
  put("vertical",spec.axes[0]); put("horizontal",spec.axes[1]);
  const [label,min,max,step,start,unit]=spec.controls;
  Object.assign(dial,{min,max,step,value:start});
  put("dialLabel",label); put("min",min+unit); put("max",max+unit);
  el("groupRow").hidden=!spec.group;
  if(spec.group) {
    put("groupLabel",spec.group[0]);
    group.replaceChildren(...spec.group[1].map(g=>new Option(g,g)));
  }
  plot.classList.toggle("categorical",captured());
  update();
}

function pick(e) {
  if(captured() || !plotBounds) return;
  const {left,right,last}=plotBounds;
  const t=(e.clientX-plot.getBoundingClientRect().left-left)/(right-left);
  dial.value=Number(dial.min)+Math.max(0,Math.min(last,Math.round(t*last)))*Number(dial.step);
  update();
}
async function start() {
  try {
    const response=await fetch("series.json");
    if(!response.ok) throw new Error();
    data=await response.json();
    el("bench").hidden=false;
    choose(mode);
    el("loading").hidden=true;
    document.querySelectorAll("nav button").forEach(b=>b.onclick=()=>choose(b.dataset.mode));
    el("reset").onclick=()=>choose(mode);
    el("methodLink").onclick=()=>{el("method").open=true;};
    dial.oninput=group.onchange=update;
    el("table").ontoggle=()=>{if(el("table").open) grid();};
    plot.onpointerdown=e=>{if(!captured()){plot.setPointerCapture(e.pointerId);pick(e);}};
    plot.onpointermove=e=>{if(plot.hasPointerCapture(e.pointerId)) pick(e);};
    new ResizeObserver(draw).observe(plot);
  } catch {
    el("bench").hidden=true;
    el("loading").hidden=false;
    put("loading","The measurements could not load. Serve the complete docs folder over HTTP and reload.");
  }
}
start();
