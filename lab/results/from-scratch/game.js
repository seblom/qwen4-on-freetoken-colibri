// Prisma - Italian falling-gems puzzle game
(function() {
    'use strict';

    const canvas = document.getElementById('game');
    const ctx = canvas.getContext('2d');

    const COLS = 8;
    const ROWS = 16;
    const CELL = 32;
    const BOARD_X = 200;
    const BOARD_Y = 80;
    const COLORS = ['rosso', 'blu', 'verde', 'giallo', 'viola'];
    const COLOR_HEX = {
        'rosso': '#e63946',
        'blu': '#457b9d',
        'verde': '#2a9d8f',
        'giallo': '#e9c46a',
        'viola': '#9b5de5'
    };
    const COLOR_DARK = {
        'rosso': '#9b1b24',
        'blu': '#1d4e6e',
        'verde': '#1a6b61',
        'giallo': '#b8943a',
        'viola': '#6a2fb5'
    };

    let board = [];
    let piece = null;
    let nextPiece = null;
    let score = 0;
    let level = 1;
    let linesCleared = 0;
    let paused = false;
    let gameOver = false;
    let started = false;
    let dropTimer = 0;
    let dropInterval = 800;
    let lastTime = 0;
    let animating = false;
    let clearAnim = [];
    let cascadeCount = 0;

    function createPiece() {
        let colors = [];
        for (let i = 0; i < 3; i++) {
            colors.push(COLORS[Math.floor(Math.random() * COLORS.length)]);
        }
        return {
            x: Math.floor(COLS / 2) - 1,
            y: 0,
            colors: colors
        };
    }

    function initBoard() {
        board = [];
        for (let r = 0; r < ROWS; r++) {
            board.push(new Array(COLS).fill(null));
        }
    }

    function resetGame() {
        initBoard();
        score = 0;
        level = 1;
        linesCleared = 0;
        dropInterval = 800;
        paused = false;
        gameOver = false;
        started = true;
        animating = false;
        clearAnim = [];
        cascadeCount = 0;
        piece = createPiece();
        nextPiece = createPiece();
        dropTimer = 0;
    }

    function collides(p, boardState) {
        for (let i = 0; i < 3; i++) {
            let bx = p.x + i;
            let by = p.y;
            if (bx < 0 || bx >= COLS || by >= ROWS) return true;
            if (by >= 0 && boardState[by][bx] !== null) return true;
        }
        return false;
    }

    function movePiece(dx) {
        if (!piece || paused || gameOver || animating) return;
        let oldX = piece.x;
        piece.x += dx;
        if (collides(piece, board)) {
            piece.x = oldX;
        }
    }

    function cycleColors() {
        if (!piece || paused || gameOver || animating) return;
        let idx = COLORS.indexOf(piece.colors[0]);
        piece.colors[0] = COLORS[(idx + 1) % COLORS.length];
    }

    function cycleColorAt(index) {
        if (!piece || paused || gameOver || animating) return;
        let idx = COLORS.indexOf(piece.colors[index]);
        piece.colors[index] = COLORS[(idx + 1) % COLORS.length];
    }

    function softDrop() {
        if (!piece || paused || gameOver || animating) return;
        piece.y++;
        if (collides(piece, board)) {
            piece.y--;
            lockPiece();
        } else {
            score += 1;
        }
        dropTimer = 0;
    }

    function hardDrop() {
        if (!piece || paused || gameOver || animating) return;
        let dropped = 0;
        while (true) {
            piece.y++;
            if (collides(piece, board)) {
                piece.y--;
                break;
            }
            dropped++;
        }
        score += dropped * 2;
        lockPiece();
    }

    function lockPiece() {
        for (let i = 0; i < 3; i++) {
            let bx = piece.x + i;
            let by = piece.y;
            if (by >= 0 && by < ROWS && bx >= 0 && bx < COLS) {
                board[by][bx] = piece.colors[i];
            }
        }
        piece = null;
        checkAndClear();
    }

    function findGroups() {
        let visited = [];
        for (let r = 0; r < ROWS; r++) {
            visited.push(new Array(COLS).fill(false));
        }
        let groups = [];

        for (let r = 0; r < ROWS; r++) {
            for (let c = 0; c < COLS; c++) {
                if (board[r][c] === null || visited[r][c]) continue;
                let color = board[r][c];
                let group = [];
                let stack = [[r, c]];
                while (stack.length > 0) {
                    let [cr, cc] = stack.pop();
                    if (cr < 0 || cr >= ROWS || cc < 0 || cc >= COLS) continue;
                    if (visited[cr][cc]) continue;
                    if (board[cr][cc] !== color) continue;
                    visited[cr][cc] = true;
                    group.push([cr, cc]);
                    stack.push([cr - 1, cc], [cr + 1, cc], [cr, cc - 1], [cr, cc + 1]);
                }
                if (group.length >= 4) {
                    groups.push(group);
                }
            }
        }
        return groups;
    }

    function checkAndClear() {
        let groups = findGroups();
        if (groups.length > 0) {
            cascadeCount++;
            let cells = [];
            for (let g of groups) {
                for (let [r, c] of g) {
                    cells.push([r, c]);
                }
            }
            let pts = cells.length * 10 * cascadeCount;
            score += pts;
            linesCleared += cells.length;

            animating = true;
            clearAnim = cells;

            setTimeout(() => {
                for (let [r, c] of cells) {
                    board[r][c] = null;
                }
                applyGravity();
                animating = false;
                clearAnim = [];
                setTimeout(() => {
                    checkAndClear();
                }, 200);
            }, 300);
        } else {
            cascadeCount = 0;
            if (!piece) {
                piece = nextPiece;
                nextPiece = createPiece();
                if (collides(piece, board)) {
                    gameOver = true;
                }
            }
            let newLevel = Math.floor(linesCleared / 30) + 1;
            if (newLevel > level) {
                level = newLevel;
                dropInterval = Math.max(100, 800 - (level - 1) * 70);
            }
        }
    }

    function applyGravity() {
        for (let c = 0; c < COLS; c++) {
            let stack = [];
            for (let r = ROWS - 1; r >= 0; r--) {
                if (board[r][c] !== null) {
                    stack.push(board[r][c]);
                }
            }
            for (let r = ROWS - 1; r >= 0; r--) {
                let idx = ROWS - 1 - r;
                board[r][c] = idx < stack.length ? stack[idx] : null;
            }
        }
    }

    function drawGem(x, y, color, size, flash) {
        let cx = x + size / 2;
        let cy = y + size / 2;
        let r = size * 0.4;

        ctx.save();
        if (flash) {
            ctx.globalAlpha = 0.5 + 0.5 * Math.sin(Date.now() / 50);
        }

        ctx.beginPath();
        ctx.moveTo(cx, cy - r);
        ctx.lineTo(cx + r, cy);
        ctx.lineTo(cx, cy + r);
        ctx.lineTo(cx - r, cy);
        ctx.closePath();

        ctx.fillStyle = COLOR_HEX[color] || color;
        ctx.fill();
        ctx.strokeStyle = COLOR_DARK[color] || '#333';
        ctx.lineWidth = 2;
        ctx.stroke();

        ctx.beginPath();
        ctx.moveTo(cx - r * 0.3, cy - r * 0.3);
        ctx.lineTo(cx, cy - r * 0.6);
        ctx.lineTo(cx + r * 0.1, cy - r * 0.2);
        ctx.closePath();
        ctx.fillStyle = 'rgba(255,255,255,0.4)';
        ctx.fill();

        ctx.restore();
    }

    function drawBoard() {
        ctx.fillStyle = '#1d1d2b';
        ctx.fillRect(BOARD_X, BOARD_Y, COLS * CELL, ROWS * CELL);

        ctx.strokeStyle = '#2a2a3e';
        ctx.lineWidth = 1;
        for (let r = 0; r <= ROWS; r++) {
            ctx.beginPath();
            ctx.moveTo(BOARD_X, BOARD_Y + r * CELL);
            ctx.lineTo(BOARD_X + COLS * CELL, BOARD_Y + r * CELL);
            ctx.stroke();
        }
        for (let c = 0; c <= COLS; c++) {
            ctx.beginPath();
            ctx.moveTo(BOARD_X + c * CELL, BOARD_Y);
            ctx.lineTo(BOARD_X + c * CELL, BOARD_Y + ROWS * CELL);
            ctx.stroke();
        }

        for (let r = 0; r < ROWS; r++) {
            for (let c = 0; c < COLS; c++) {
                if (board[r][c] !== null) {
                    let flash = clearAnim.some(([ar, ac]) => ar === r && ac === c);
                    drawGem(BOARD_X + c * CELL, BOARD_Y + r * CELL, board[r][c], CELL, flash);
                }
            }
        }

        if (piece) {
            for (let i = 0; i < 3; i++) {
                let bx = piece.x + i;
                let by = piece.y;
                if (by >= 0) {
                    drawGem(BOARD_X + bx * CELL, BOARD_Y + by * CELL, piece.colors[i], CELL, false);
                }
            }
            let ghost = { x: piece.x, y: piece.y, colors: piece.colors };
            while (!collides(ghost, board)) {
                ghost.y++;
            }
            ghost.y--;
            for (let i = 0; i < 3; i++) {
                let bx = ghost.x + i;
                let by = ghost.y;
                if (by >= 0 && by < ROWS) {
                    ctx.save();
                    ctx.globalAlpha = 0.3;
                    drawGem(BOARD_X + bx * CELL, BOARD_Y + by * CELL, piece.colors[i], CELL, false);
                    ctx.restore();
                }
            }
        }
    }

    function drawUI() {
        ctx.fillStyle = '#f1faee';
        ctx.font = 'bold 28px Georgia, serif';
        ctx.textAlign = 'center';
        ctx.fillText('PRISMA', 400, 40);

        ctx.textAlign = 'left';
        ctx.font = '16px Georgia, serif';
        ctx.fillStyle = '#a8dadc';
        ctx.fillText('Punti', 30, 120);
        ctx.fillStyle = '#f1faee';
        ctx.font = 'bold 22px Georgia, serif';
        ctx.fillText(score.toString(), 30, 148);

        ctx.fillStyle = '#a8dadc';
        ctx.font = '16px Georgia, serif';
        ctx.fillText('Livello', 30, 190);
        ctx.fillStyle = '#f1faee';
        ctx.font = 'bold 22px Georgia, serif';
        ctx.fillText(level.toString(), 30, 218);

        ctx.fillStyle = '#a8dadc';
        ctx.font = '16px Georgia, serif';
        ctx.fillText('Gemme', 30, 260);
        ctx.fillStyle = '#f1faee';
        ctx.font = 'bold 22px Georgia, serif';
        ctx.fillText(linesCleared.toString(), 30, 288);

        ctx.fillStyle = '#a8dadc';
        ctx.font = '16px Georgia, serif';
        ctx.textAlign = 'left';
        ctx.fillText('Prossima', 520, 120);

        if (nextPiece) {
            for (let i = 0; i < 3; i++) {
                drawGem(520 + i * 40, 135, nextPiece.colors[i], 36, false);
            }
        }

        ctx.fillStyle = '#6c757d';
        ctx.font = '13px Georgia, serif';
        ctx.textAlign = 'left';
        let cy = 220;
        ctx.fillText('\u2190 \u2192 Muovi', 520, cy); cy += 22;
        ctx.fillText('\u2191 Cicla colore', 520, cy); cy += 22;
        ctx.fillText('1/2/3 Colore pos.', 520, cy); cy += 22;
        ctx.fillText('\u2193 Caduta morbida', 520, cy); cy += 22;
        ctx.fillText('Spazio Caduta dura', 520, cy); cy += 22;
        ctx.fillText('P Pausa', 520, cy); cy += 22;
        ctx.fillText('R Ricomincia', 520, cy);

        if (paused) {
            ctx.fillStyle = 'rgba(0,0,0,0.7)';
            ctx.fillRect(BOARD_X, BOARD_Y, COLS * CELL, ROWS * CELL);
            ctx.fillStyle = '#f1faee';
            ctx.font = 'bold 32px Georgia, serif';
            ctx.textAlign = 'center';
            ctx.fillText('PAUSA', BOARD_X + COLS * CELL / 2, BOARD_Y + ROWS * CELL / 2);
        }

        if (gameOver) {
            ctx.fillStyle = 'rgba(0,0,0,0.8)';
            ctx.fillRect(BOARD_X, BOARD_Y, COLS * CELL, ROWS * CELL);
            ctx.fillStyle = '#e63946';
            ctx.font = 'bold 28px Georgia, serif';
            ctx.textAlign = 'center';
            ctx.fillText('GAME OVER', BOARD_X + COLS * CELL / 2, BOARD_Y + ROWS * CELL / 2 - 20);
            ctx.fillStyle = '#f1faee';
            ctx.font = '18px Georgia, serif';
            ctx.fillText('Premi R per ricominciare', BOARD_X + COLS * CELL / 2, BOARD_Y + ROWS * CELL / 2 + 20);
        }

        if (!started) {
            ctx.fillStyle = 'rgba(0,0,0,0.85)';
            ctx.fillRect(0, 0, 800, 640);
            ctx.fillStyle = '#f1faee';
            ctx.font = 'bold 48px Georgia, serif';
            ctx.textAlign = 'center';
            ctx.fillText('PRISMA', 400, 250);
            ctx.font = '20px Georgia, serif';
            ctx.fillStyle = '#a8dadc';
            ctx.fillText('Un puzzle di gemme cadenti', 400, 290);
            ctx.fillStyle = '#f1faee';
            ctx.font = '18px Georgia, serif';
            ctx.fillText('Premi Invio per iniziare', 400, 350);
        }
    }

    function draw() {
        ctx.fillStyle = '#0d1b2a';
        ctx.fillRect(0, 0, 800, 640);
        drawBoard();
        drawUI();
    }

    function gameLoop(time) {
        if (!lastTime) lastTime = time;
        let dt = time - lastTime;
        lastTime = time;

        if (started && !paused && !gameOver && !animating && piece) {
            dropTimer += dt;
            if (dropTimer >= dropInterval) {
                dropTimer = 0;
                piece.y++;
                if (collides(piece, board)) {
                    piece.y--;
                    lockPiece();
                }
            }
        }

        draw();
        requestAnimationFrame(gameLoop);
    }

    document.addEventListener('keydown', function(e) {
        if (!started) {
            if (e.key === 'Enter') {
                resetGame();
            }
            return;
        }

        if (e.key === 'r' || e.key === 'R') {
            resetGame();
            return;
        }

        if (e.key === 'p' || e.key === 'P') {
            paused = !paused;
            return;
        }

        if (paused || gameOver) return;

        switch (e.key) {
            case 'ArrowLeft':
                e.preventDefault();
                movePiece(-1);
                break;
            case 'ArrowRight':
                e.preventDefault();
                movePiece(1);
                break;
            case 'ArrowDown':
                e.preventDefault();
                softDrop();
                break;
            case 'ArrowUp':
                e.preventDefault();
                cycleColors();
                break;
            case ' ':
                e.preventDefault();
                hardDrop();
                break;
            case '1':
                cycleColorAt(0);
                break;
            case '2':
                cycleColorAt(1);
                break;
            case '3':
                cycleColorAt(2);
                break;
        }
    });

    if (typeof module !== 'undefined' && module.exports) {
        module.exports = {
            createPiece, initBoard, resetGame, collides, movePiece,
            cycleColors, cycleColorAt, softDrop, hardDrop, lockPiece,
            findGroups, checkAndClear, applyGravity,
            getBoard: () => board,
            getPiece: () => piece,
            setBoard: (b) => { board = b; },
            setPiece: (p) => { piece = p; },
            getScore: () => score,
            setScore: (s) => { score = s; },
            getGameOver: () => gameOver,
            getPaused: () => paused,
            getStarted: () => started,
            getLevel: () => level,
            getLinesCleared: () => linesCleared,
            COLORS, COLS, ROWS, CELL
        };
    }

    initBoard();
    requestAnimationFrame(gameLoop);
})();
