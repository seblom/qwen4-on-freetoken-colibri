const assert = require('node:assert');
const vm = require('node:vm');
const fs = require('node:fs');

const mockCtx = {
    fillStyle:'',strokeStyle:'',lineWidth:1,globalAlpha:1,font:'',textAlign:'',
    fillRect(){},strokeRect(){},clearRect(){},beginPath(){},closePath(){},
    moveTo(){},lineTo(){},fill(){},stroke(){},arc(){},fillText(){},save(){},restore(){}
};
const mockCanvas = { width:800, height:640, getContext:()=>mockCtx };
let keydownHandler = null;
const mockDocument = {
    getElementById:(id)=>id==='game'?mockCanvas:null,
    addEventListener:(e,fn)=>{if(e==='keydown')keydownHandler=fn;}
};
const sandbox = {
    document:mockDocument,
    requestAnimationFrame:(fn)=>0,
    setTimeout:(fn)=>{fn();return 0;},
    Date:{now:()=>0},
    Math, console,
    module:{exports:{}}
};
sandbox.window = sandbox;

const code = fs.readFileSync('./game.js','utf8');
vm.createContext(sandbox);
vm.runInContext(code, sandbox);
const G = sandbox.module.exports;

let passed = 0;
function test(name, fn) {
    try { fn(); passed++; console.log('PASS: '+name); }
    catch(e) { console.log('FAIL: '+name+' -> '+e.message); }
}

test('Board init', ()=>{
    G.initBoard();
    let b = G.getBoard();
    assert.strictEqual(b.length, 16);
    assert.strictEqual(b[0].length, 8);
    assert.strictEqual(b[0][0], null);
});

test('Piece creation', ()=>{
    let p = G.createPiece();
    assert.strictEqual(p.colors.length, 3);
    assert.ok(G.COLORS.includes(p.colors[0]));
});

test('Collision - empty board', ()=>{
    G.initBoard();
    let p = {x:3,y:0,colors:['rosso','blu','verde']};
    assert.strictEqual(G.collides(p, G.getBoard()), false);
});

test('Collision - with gem', ()=>{
    G.initBoard();
    G.getBoard()[15][3] = 'rosso';
    let p = {x:3,y:15,colors:['rosso','blu','verde']};
    assert.strictEqual(G.collides(p, G.getBoard()), true);
});

test('Collision - walls', ()=>{
    G.initBoard();
    assert.strictEqual(G.collides({x:-1,y:0,colors:['rosso','blu','verde']}, G.getBoard()), true);
    assert.strictEqual(G.collides({x:6,y:0,colors:['rosso','blu','verde']}, G.getBoard()), true);
});

test('Move piece', ()=>{
    G.initBoard();
    G.setPiece({x:3,y:0,colors:['rosso','blu','verde']});
    G.movePiece(-1);
    assert.strictEqual(G.getPiece().x, 2);
    G.movePiece(1);
    assert.strictEqual(G.getPiece().x, 3);
});

test('Move blocked by wall', ()=>{
    G.initBoard();
    G.setPiece({x:0,y:0,colors:['rosso','blu','verde']});
    G.movePiece(-1);
    assert.strictEqual(G.getPiece().x, 0);
});

test('Cycle colors', ()=>{
    G.setPiece({x:3,y:0,colors:['rosso','blu','verde']});
    G.cycleColors();
    assert.strictEqual(G.getPiece().colors[0], 'blu');
    G.cycleColorAt(2);
    assert.strictEqual(G.getPiece().colors[2], 'giallo');
});

test('Find groups of 4+', ()=>{
    G.initBoard();
    G.getBoard()[15][0]='rosso'; G.getBoard()[15][1]='rosso';
    G.getBoard()[14][0]='rosso'; G.getBoard()[14][1]='rosso';
    let groups = G.findGroups();
    assert.strictEqual(groups.length, 1);
    assert.strictEqual(groups[0].length, 4);
});

test('No group with 3', ()=>{
    G.initBoard();
    G.getBoard()[15][0]='rosso'; G.getBoard()[15][1]='rosso'; G.getBoard()[14][0]='rosso';
    let groups = G.findGroups();
    assert.strictEqual(groups.length, 0);
});

test('Gravity', ()=>{
    G.initBoard();
    G.getBoard()[15][0]='rosso';
    G.getBoard()[10][0]='blu';
    G.applyGravity();
    assert.strictEqual(G.getBoard()[15][0],'blu');
    assert.strictEqual(G.getBoard()[14][0],'rosso');
    assert.strictEqual(G.getBoard()[10][0],null);
});

test('Reset game', ()=>{
    G.resetGame();
    assert.strictEqual(G.getScore(), 0);
    assert.strictEqual(G.getGameOver(), false);
    assert.strictEqual(G.getStarted(), true);
    assert.ok(G.getPiece() !== null);
});

test('Soft drop', ()=>{
    G.resetGame();
    let startY = G.getPiece().y;
    G.softDrop();
    assert.ok(G.getPiece().y > startY || G.getGameOver());
});

test('Hard drop locks piece', ()=>{
    G.resetGame();
    G.hardDrop();
    // After hard drop, piece should be null (waiting for clear check)
    assert.strictEqual(G.getPiece(), null);
});

console.log('\nResults: '+passed+'/15 tests passed');
