(function(){
var C=document.getElementById('game'),X=C.getContext('2d');
var W=800,H=640,BC=8,BR=14,CS=36,BX=16,BY=120;
var COL=['#000','#ff2255','#22ddff','#44ff66','#ffaa00'];
var SYM=['','\u25C6','\u25CF','\u25B2','\u2605'];
var NM=['','RUBINO','ACQUA','SMERALDO','AMBRA'];
var GCOL=['#000','#cc1144','#1199cc','#22bb44','#cc8800'];
var SPD=[800,650,520,420,340,270,210,160,120,90,70];
var board,px,py,pc,nxpc,sc,chn,lv,ov,ps,tm,st,at,btns;
function mkB(){var b=[];for(var r=0;r<BR;r++){b[r]=[];for(var c=0;c<BC;c++)b[r][c]=0;}return b;}
function rc(){return 1+Math.floor(Math.random()*4);}
function init(){board=mkB();px=3;py=0;pc=[rc(),rc(),rc()];nxpc=[rc(),rc(),rc()];sc=0;chn=0;lv=1;ov=false;ps=false;tm=0;st=0;at=true;btns=mkBtns();}
function mkBtns(){return[
{x:520,y:430,w:70,h:36,l:'\u25C0',a:function(){mv(-1);}},
{x:600,y:430,w:70,h:36,l:'\u25B6',a:function(){mv(1);}},
{x:520,y:475,w:70,h:36,l:'\u25BC',a:function(){sd();}},
{x:600,y:475,w:70,h:36,l:'\u21BB',a:function(){cyc();}},
{x:520,y:520,w:150,h:36,l:'CADUTA',a:function(){drp();}},
{x:520,y:565,w:70,h:36,l:'P',a:function(){tog();}},
{x:600,y:565,w:70,h:36,l:'R',a:function(){init();startGame();}}
];}
function spd(){return SPD[Math.min(lv-1,SPD.length-1)];}
function ok(nx,ny){if(nx<0||nx>=BC||ny>=BR)return false;if(ny<0)return true;return board[ny][nx]===0;}
function fit(){for(var i=0;i<3;i++){if(!ok(px,py+i))return false;}return true;}
function mv(d){if(at||ov||ps)return;if(fit()&&ok(px+d,py))px+=d;}
function sd(){if(at||ov||ps)return;if(fit()&&ok(px,py+1))py++;else lock();}
function cyc(){if(at||ov||ps)return;var t=pc[0];pc[0]=pc[1];pc[1]=pc[2];pc[2]=t;}
function drp(){if(at||ov||ps)return;while(fit()&&ok(px,py+1))py++;lock();}
function tog(){if(at||ov)return;ps=!ps;}
function lock(){
for(var i=0;i<3;i++){var by=py+i;if(by>=0&&by<BR&&px>=0&&px<BC)board[by][px]=pc[i];}
if(py<0){ov=true;return;}
chn=0;res();
px=3;py=0;pc=nxpc.slice();nxpc=[rc(),rc(),rc()];
if(!fit()){ov=true;}
}
function res(){
var ch=true;
while(ch){
ch=false;
var vis=[],rem=[];
for(var r=0;r<BR;r++){vis[r]=[];rem[r]=[];for(var c=0;c<BC;c++){vis[r][c]=false;rem[r][c]=false;}}
for(var r=0;r<BR;r++)for(var c=0;c<BC;c++){
if(board[r][c]===0||vis[r][c])continue;
var col=board[r][c],grp=[],q=[[r,c]];vis[r][c]=true;
while(q.length){var p=q.shift();grp.push(p);
var dr=[-1,1,0,0],dc=[0,0,-1,1];
for(var d=0;d<4;d++){var nr=p[0]+dr[d],nc=p[1]+dc[d];
if(nr>=0&&nr<BR&&nc>=0&&nc<BC&&!vis[nr][nc]&&board[nr][nc]===col){vis[nr][nc]=true;q.push([nr,nc]);}
}}
if(grp.length>=4){ch=true;for(var g=0;g<grp.length;g++)rem[grp[g][0]][grp[g][1]]=true;}
}
if(ch){
chn++;
for(var r=0;r<BR;r++)for(var c=0;c<BC;c++)if(rem[r][c])board[r][c]=0;
sc+=chn*100*chn;
grav();
var nl=Math.floor(sc/1000)+1;if(nl>10)nl=10;if(nl>lv)lv=nl;
}
}
}
function grav(){
for(var c=0;c<BC;c++){
var w=BR-1;
for(var r=BR-1;r>=0;r--){if(board[r][c]!==0){var v=board[r][c];board[r][c]=0;board[w][c]=v;w--;}}
for(var r=w;r>=0;r--)board[r][c]=0;
}
}
function upd(dt){
if(at||ov||ps)return;
tm+=dt;
if(tm>=spd()){tm=0;if(fit()&&ok(px,py+1))py++;else lock();}
}
function drawBG(){
var g=X.createLinearGradient(0,0,0,H);
g.addColorStop(0,'#080c1a');g.addColorStop(1,'#0e1430');
X.fillStyle=g;X.fillRect(0,0,W,H);
}
function drawBoard(){
X.fillStyle='#060a18';X.fillRect(BX-2,BY-2,BC*CS+4,BR*CS+4);
X.strokeStyle='#1a2555';X.lineWidth=2;X.strokeRect(BX-2,BY-2,BC*CS+4,BR*CS+4);
for(var r=0;r<BR;r++)for(var c=0;c<BC;c++){
var x=BX+c*CS,y=BY+r*CS;
X.fillStyle='#0a0f22';X.fillRect(x,y,CS,CS);
X.strokeStyle='#141e3a';X.lineWidth=0.5;X.strokeRect(x,y,CS,CS);
if(board[r][c]>0)drawGem(x,y,CS,board[r][c],0.85);
}
}
function drawGem(x,y,sz,col,alpha){
X.save();X.globalAlpha=alpha||1;
var cx=x+sz/2,cy=y+sz/2,hs=sz*0.42;
X.beginPath();X.moveTo(cx,cy-hs);X.lineTo(cx+hs,cy);X.lineTo(cx,cy+hs);X.lineTo(cx-hs,cy);X.closePath();
X.fillStyle=COL[col];X.fill();
X.strokeStyle=GCOL[col];X.lineWidth=1.5;X.stroke();
X.beginPath();X.moveTo(cx,cy-hs);X.lineTo(cx+hs*0.3,cy-hs*0.15);X.lineTo(cx-hs*0.3,cy-hs*0.15);X.closePath();
X.fillStyle='rgba(255,255,255,0.3)';X.fill();
X.fillStyle='#fff';X.font='bold '+(sz*0.35)+'px sans-serif';X.textAlign='center';X.textBaseline='middle';
X.fillText(SYM[col],cx,cy+1);
X.restore();
}
function drawActive(){
if(ov)return;
for(var i=0;i<3;i++){
var gy=py+i;
if(gy>=0)drawGem(BX+px*CS,BY+gy*CS,CS,pc[i],1);
}
var lg=py;while(lg+3<=BR&&ok(px,lg+3))lg++;
for(var i=0;i<3;i++){
var gy=lg+i;
if(gy>=0&&gy<BR){X.save();X.globalAlpha=0.25;drawGem(BX+px*CS,BY+gy*CS,CS,pc[i],0.25);X.restore();}
}
}
function drawPanel(){
var px2=320;
X.fillStyle='#0c1228';X.fillRect(px2,10,W-px2-10,H-20);
X.strokeStyle='#1a2555';X.lineWidth=1.5;X.strokeRect(px2,10,W-px2-10,H-20);
X.fillStyle='#aabbff';X.font='bold 32px sans-serif';X.textAlign='center';
X.fillText('PRISMA',px2+(W-px2-10)/2,52);
X.strokeStyle='#3344aa';X.lineWidth=1;X.beginPath();X.moveTo(px2+20,65);X.lineTo(W-30,65);X.stroke();
X.fillStyle='#8899cc';X.font='14px sans-serif';X.textAlign='left';
var lx=px2+20;
X.fillText('PUNTEGGIO',lx,95);
X.fillStyle='#fff';X.font='bold 22px sans-serif';X.fillText(''+sc,lx,120);
X.fillStyle='#8899cc';X.font='14px sans-serif';X.fillText('CATENA',lx,150);
X.fillStyle=chn>0?'#ffcc00':'#fff';X.font='bold 18px sans-serif';X.fillText('x'+chn,lx,172);
X.fillStyle='#8899cc';X.font='14px sans-serif';X.fillText('LIVELLO',lx,200);
X.fillStyle='#fff';X.font='bold 18px sans-serif';X.fillText(''+lv,lx,222);
X.fillStyle='#8899cc';X.font='14px sans-serif';X.fillText('PROSSIMO',lx,260);
for(var i=0;i<3;i++){
drawGem(lx+i*44,275,38,nxpc[i],1);
}
X.fillStyle='#556699';X.font='12px sans-serif';
var cy2=340;
X.fillText('CONTROLLI:',lx,cy2);
X.fillStyle='#7788aa';X.font='11px sans-serif';
X.fillText('\u2190 \u2192  Muovi',lx,cy2+20);
X.fillText('\u2191  Cambia colori',lx,cy2+38);
X.fillText('\u2193  Discesa',lx,cy2+56);
X.fillText('Spazio  Caduta',lx,cy2+74);
X.fillText('P  Pausa   R  Ricomincia',lx,cy2+92);
X.fillStyle='#556699';X.font='12px sans-serif';
X.fillText('GEMME:',lx,cy2+120);
for(var i=1;i<=4;i++){
drawGem(lx+(i-1)*36,cy2+130,28,i,1);
X.fillStyle=COL[i];X.font='9px sans-serif';X.textAlign='left';
X.fillText(NM[i],lx+(i-1)*36,cy2+168);
}
X.textAlign='left';
}
function drawBtns(){
for(var i=0;i<btns.length;i++){
var b=btns[i];
X.fillStyle='#1a2555';X.fillRect(b.x,b.y,b.w,b.h);
X.strokeStyle='#3355aa';X.lineWidth=1;X.strokeRect(b.x,b.y,b.w,b.h);
X.fillStyle='#aabbff';X.font='bold 14px sans-serif';X.textAlign='center';X.textBaseline='middle';
X.fillText(b.l,b.x+b.w/2,b.y+b.h/2);
}
X.textAlign='left';X.textBaseline='alphabetic';
}
function drawAttract(){
X.fillStyle='rgba(0,0,0,0.7)';X.fillRect(0,0,W,H);
X.fillStyle='#aabbff';X.font='bold 48px sans-serif';X.textAlign='center';
X.fillText('PRISMA',W/2,200);
for(var i=1;i<=4;i++)drawGem(W/2-80+(i-1)*50,230,40,i,1);
X.fillStyle='#7788bb';X.font='20px sans-serif';
X.fillText('Puzzle di Gemme',W/2,310);
X.fillStyle='#fff';X.font='18px sans-serif';
X.fillText('Premi INVIO o tocca per iniziare',W/2,370);
X.fillStyle='#556699';X.font='14px sans-serif';
X.fillText('Rimuovi gruppi di 4+ gemme uguali',W/2,420);
X.fillText('Collega verticalmente per aumentare la catena',W/2,445);
X.textAlign='left';
}
function drawPause(){
X.fillStyle='rgba(0,0,0,0.6)';X.fillRect(0,0,W,H);
X.fillStyle='#ffcc00';X.font='bold 36px sans-serif';X.textAlign='center';
X.fillText('PAUSA',W/2,H/2);
X.fillStyle='#aabbcc';X.font='16px sans-serif';
X.fillText('Premi P per riprendere',W/2,H/2+35);
X.textAlign='left';
}
function drawOver(){
X.fillStyle='rgba(0,0,0,0.75)';X.fillRect(0,0,W,H);
X.fillStyle='#ff4466';X.font='bold 40px sans-serif';X.textAlign='center';
X.fillText('GAME OVER',W/2,250);
X.fillStyle='#fff';X.font='24px sans-serif';
X.fillText('Punteggio: '+sc,W/2,300);
X.fillStyle='#aabbcc';X.font='16px sans-serif';
X.fillText('Premi R o tocca per ricominciare',W/2,350);
X.textAlign='left';
}
function render(){
drawBG();drawBoard();
if(!at&&!ov)drawActive();
drawPanel();drawBtns();
if(at)drawAttract();
if(ps&&!ov)drawPause();
if(ov)drawOver();
}
var lastT=0;
function loop(t){
if(!lastT)lastT=t;
var dt=t-lastT;lastT=t;
upd(dt);
render();
requestAnimationFrame(loop);
}
function startGame(){if(at){at=false;tm=0;lastT=0;}}
document.addEventListener('keydown',function(e){
var k=e.key;
if(at&&(k==='Enter'||k===' ')){startGame();e.preventDefault();return;}
if(ov&&k.toLowerCase()==='r'){init();startGame();e.preventDefault();return;}
if(k.toLowerCase()==='p'){tog();e.preventDefault();return;}
if(k.toLowerCase()==='r'){init();startGame();e.preventDefault();return;}
if(ps||ov||at)return;
if(k==='ArrowLeft'){mv(-1);e.preventDefault();}
else if(k==='ArrowRight'){mv(1);e.preventDefault();}
else if(k==='ArrowDown'){sd();e.preventDefault();}
else if(k==='ArrowUp'){cyc();e.preventDefault();}
else if(k===' '){drp();e.preventDefault();}
});
C.addEventListener('click',function(e){
var rect=C.getBoundingClientRect();
var sx=W/rect.width,sy=H/rect.height;
var mx=(e.clientX-rect.left)*sx,my=(e.clientY-rect.top)*sy;
if(at){startGame();return;}
if(ov){init();startGame();return;}
for(var i=0;i<btns.length;i++){
var b=btns[i];
if(mx>=b.x&&mx<=b.x+b.w&&my>=b.y&&my<=b.y+b.h){b.a();return;}
}
});
C.addEventListener('touchstart',function(e){
e.preventDefault();
var t=e.changedTouches[0];
var rect=C.getBoundingClientRect();
var sx=W/rect.width,sy=H/rect.height;
var mx=(t.clientX-rect.left)*sx,my=(t.clientY-rect.top)*sy;
if(at){startGame();return;}
if(ov){init();startGame();return;}
for(var i=0;i<btns.length;i++){
var b=btns[i];
if(mx>=b.x&&mx<=b.x+b.w&&my>=b.y&&my<=b.y+b.h){b.a();return;}
}
},{passive:false});
init();
requestAnimationFrame(loop);
window.prisma={
move:function(dx){mv(dx);},
cycle:function(){cyc();},
drop:function(){drp();},
restart:function(){init();startGame();},
pause:function(){tog();},
state:function(){return{board:board.map(function(r){return r.slice();}),active:{x:px,y:py,colors:pc.slice()},next:nxpc.slice(),score:sc,paused:ps,over:ov};}
};
})();
