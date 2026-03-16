/**
 * VTT Canvas Renderer
 * Draws grid, tokens, and handles interaction on an HTML5 canvas.
 */

class VTT {
    constructor(canvasElement) {
        this.canvas = canvasElement;
        this.ctx = canvasElement.getContext('2d');
        this.gridSize = 40; // pixels per cell
        this.mapSize = 20;
        this.gameState = null;
        this.selectedToken = null;
        this.hoveredCell = null;
        this.dragging = false;
        this.dragToken = null;

        // Colors by token type
        this.colors = {
            player: { fill: '#4fc3f7', stroke: '#0288d1', label: '#fff' },
            monster: { fill: '#e94560', stroke: '#b71c1c', label: '#fff' },
            npc: { fill: '#ab47bc', stroke: '#7b1fa2', label: '#fff' }
        };

        this._bindEvents();
        this._resizeCanvas();
    }

    _resizeCanvas() {
        const size = this.mapSize * this.gridSize;
        this.canvas.width = size;
        this.canvas.height = size;
    }

    _bindEvents() {
        this.canvas.addEventListener('click', (e) => this._onClick(e));
        this.canvas.addEventListener('mousemove', (e) => this._onMouseMove(e));
        this.canvas.addEventListener('mousedown', (e) => this._onMouseDown(e));
        this.canvas.addEventListener('mouseup', (e) => this._onMouseUp(e));
        this.canvas.addEventListener('contextmenu', (e) => {
            e.preventDefault();
            this._onRightClick(e);
        });
    }

    _getCell(e) {
        const rect = this.canvas.getBoundingClientRect();
        const x = Math.floor((e.clientX - rect.left) / this.gridSize);
        const y = Math.floor((e.clientY - rect.top) / this.gridSize);
        return { x, y };
    }

    _onClick(e) {
        const cell = this._getCell(e);
        const token = this._getTokenAt(cell.x, cell.y);

        if (token) {
            this.selectToken(token.id);
        } else {
            this.clearSelection();
        }
    }

    _onMouseDown(e) {
        if (e.button !== 0) return;
        const cell = this._getCell(e);
        const token = this._getTokenAt(cell.x, cell.y);

        if (token) {
            this.dragging = true;
            this.dragToken = token;
        }
    }

    _onMouseUp(e) {
        if (!this.dragging || !this.dragToken) {
            this.dragging = false;
            return;
        }

        const cell = this._getCell(e);
        if (cell.x !== this.dragToken.x || cell.y !== this.dragToken.y) {
            // Emit move event
            if (this.onTokenMove) {
                this.onTokenMove(this.dragToken.id, cell.x, cell.y);
            }
        }

        this.dragging = false;
        this.dragToken = null;
    }

    _onMouseMove(e) {
        const cell = this._getCell(e);
        this.hoveredCell = cell;

        if (this.gameState) {
            this.render(this.gameState);
        }
    }

    _onRightClick(e) {
        const cell = this._getCell(e);
        const token = this._getTokenAt(cell.x, cell.y);

        if (token && this.onTokenRightClick) {
            this.onTokenRightClick(token, e);
        }
    }

    _getTokenAt(x, y) {
        if (!this.gameState || !this.gameState.tokens) return null;
        return this.gameState.tokens.find(t => t.x === x && t.y === y);
    }

    selectToken(tokenId) {
        this.selectedToken = tokenId;
        if (this.gameState) this.render(this.gameState);
        if (this.onTokenSelect) {
            const token = this.gameState.tokens.find(t => t.id === tokenId);
            this.onTokenSelect(token);
        }
    }

    clearSelection() {
        this.selectedToken = null;
        if (this.gameState) this.render(this.gameState);
        if (this.onTokenSelect) this.onTokenSelect(null);
    }

    getSelectedToken() {
        if (!this.selectedToken || !this.gameState) return null;
        return this.gameState.tokens.find(t => t.id === this.selectedToken);
    }

    render(gameState) {
        this.gameState = gameState;
        const ctx = this.ctx;
        const gs = this.gridSize;

        ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);

        // Draw grid
        ctx.strokeStyle = '#2a2a3e';
        ctx.lineWidth = 0.5;
        for (let i = 0; i <= this.mapSize; i++) {
            ctx.beginPath();
            ctx.moveTo(i * gs, 0);
            ctx.lineTo(i * gs, this.mapSize * gs);
            ctx.stroke();
            ctx.beginPath();
            ctx.moveTo(0, i * gs);
            ctx.lineTo(this.mapSize * gs, i * gs);
            ctx.stroke();
        }

        // Draw hovered cell
        if (this.hoveredCell) {
            ctx.fillStyle = '#ffffff11';
            ctx.fillRect(this.hoveredCell.x * gs, this.hoveredCell.y * gs, gs, gs);

            // Coordinate label
            ctx.fillStyle = '#ffffff44';
            ctx.font = '10px Inter, sans-serif';
            ctx.fillText(`${this.hoveredCell.x},${this.hoveredCell.y}`, this.hoveredCell.x * gs + 2, this.hoveredCell.y * gs + 10);
        }

        // Draw tokens
        if (gameState.tokens) {
            for (const token of gameState.tokens) {
                this._drawToken(token);
            }
        }
    }

    _drawToken(token) {
        const ctx = this.ctx;
        const gs = this.gridSize;
        const cx = token.x * gs + gs / 2;
        const cy = token.y * gs + gs / 2;
        const radius = gs * 0.38;
        const colors = this.colors[token.type] || this.colors.monster;

        // Token circle
        ctx.beginPath();
        ctx.arc(cx, cy, radius, 0, Math.PI * 2);
        ctx.fillStyle = colors.fill;
        ctx.fill();
        ctx.strokeStyle = colors.stroke;
        ctx.lineWidth = 2;
        ctx.stroke();

        // Selection highlight
        if (token.id === this.selectedToken) {
            ctx.strokeStyle = '#ffd700';
            ctx.lineWidth = 3;
            ctx.setLineDash([4, 3]);
            ctx.stroke();
            ctx.setLineDash([]);
        }

        // Name label
        ctx.fillStyle = colors.label;
        ctx.font = 'bold 11px Inter, sans-serif';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        const shortName = token.name ? token.name.substring(0, 6) : token.id.substring(0, 6);
        ctx.fillText(shortName, cx, cy);

        // HP bar below token
        if (token.max_hp && token.max_hp > 0) {
            const barWidth = gs * 0.7;
            const barHeight = 4;
            const barX = cx - barWidth / 2;
            const barY = cy + radius + 4;
            const hpRatio = token.hp / token.max_hp;

            // Background
            ctx.fillStyle = '#333';
            ctx.fillRect(barX, barY, barWidth, barHeight);

            // Fill
            let hpColor = '#4caf50';
            if (hpRatio < 0.25) hpColor = '#e94560';
            else if (hpRatio < 0.5) hpColor = '#ff9800';
            ctx.fillStyle = hpColor;
            ctx.fillRect(barX, barY, barWidth * hpRatio, barHeight);
        }
    }
}

// Export for use in ui.js
window.VTT = VTT;
