/**
 * VTT UI Controller
 * Handles API calls, WebSocket, and DOM interactions.
 */

class UI {
    constructor() {
        this.canvas = document.getElementById('vtt-canvas');
        this.vtt = new VTT(this.canvas);
        this.ws = null;
        this.state = { map_size: [20, 20], tokens: [], initiative: [], turn: "", combat_active: false };
        this.apiUrl = '';

        // Set up VTT callbacks
        this.vtt.onTokenSelect = (token) => this._onTokenSelect(token);
        this.vtt.onTokenMove = (tokenId, x, y) => this._onTokenMove(tokenId, x, y);
        this.vtt.onTokenRightClick = (token, e) => this._onTokenRightClick(token, e);

        // Initial render
        this.refreshState();

        // Keyboard shortcuts
        document.addEventListener('keydown', (e) => {
            if (e.target.tagName === 'INPUT') return;
            if (e.key === 'r' || e.key === 'R') this.rollDice();
            if (e.key === 'n' || e.key === 'N') this.endTurn();
            if (e.key === 'Delete' || e.key === 'Backspace') this.removeSelected();
        });
    }

    // --- API helpers ---

    async _api(endpoint, method = 'GET', body = null) {
        try {
            const opts = { method, headers: { 'Content-Type': 'application/json' } };
            if (body) opts.body = JSON.stringify(body);
            const resp = await fetch(`${this.apiUrl}/api/${endpoint}`, opts);
            return await resp.json();
        } catch (err) {
            this._log(`API error: ${err.message}`, 'system');
            return { success: false, error: err.message };
        }
    }

    // --- State management ---

    async refreshState() {
        const state = await this._api('state');
        if (state && !state.error) {
            this.state = state;
            this.vtt.render(state);
            this._updateInitiative();
        }
    }

    // --- Dice rolling ---

    async rollDice() {
        const expr = document.getElementById('dice-expr').value || '1d20';
        const result = await this._api('roll_dice', 'POST', { expression: expr });
        if (result && !result.error) {
            const kept = result.kept ? result.kept.join(', ') : result.rolls.join(', ');
            this._log(`🎲 ${expr}: [${kept}] + ${result.modifier} = ${result.total}`, 'dice');
            this.showToast(`Rolled ${result.total}!`);
        } else {
            this._log(`Dice error: ${result.error}`, 'system');
        }
    }

    // --- Token management ---

    showSpawnModal() {
        document.getElementById('spawn-modal').classList.add('show');
    }

    hideSpawnModal() {
        document.getElementById('spawn-modal').classList.remove('show');
    }

    async spawnToken() {
        const name = document.getElementById('spawn-name').value || 'Token';
        const type = document.getElementById('spawn-type').value;
        const x = parseInt(document.getElementById('spawn-x').value) || 0;
        const y = parseInt(document.getElementById('spawn-y').value) || 0;
        const hp = parseInt(document.getElementById('spawn-hp').value) || 10;

        const result = await this._api('spawn_token', 'POST', { name, type, x, y, hp });
        if (result && result.success) {
            this._log(`⚔️ ${name} spawned at (${x}, ${y})`, 'system');
            this.hideSpawnModal();
            await this.refreshState();
        } else {
            this._log(`Spawn error: ${result.error}`, 'system');
        }
    }

    async removeSelected() {
        const token = this.vtt.getSelectedToken();
        if (!token) {
            this.showToast('No token selected');
            return;
        }
        const result = await this._api('remove_token', 'POST', { token_id: token.id });
        if (result && result.success) {
            this._log(`🗑️ ${token.name || token.id} removed`, 'system');
            this.vtt.clearSelection();
            await this.refreshState();
        }
    }

    async _onTokenMove(tokenId, x, y) {
        const result = await this._api('move_token', 'POST', { token_id: tokenId, x, y });
        if (result && result.success) {
            const token = this.state.tokens.find(t => t.id === tokenId);
            const name = token ? (token.name || tokenId) : tokenId;
            this._log(`→ ${name} moved to (${x}, ${y})`, 'move');
            await this.refreshState();
        }
    }

    _onTokenSelect(token) {
        const info = document.getElementById('token-info');
        if (token) {
            info.classList.add('show');
            info.innerHTML = `<strong>${token.name || token.id}</strong><br>
                Type: ${token.type}<br>
                HP: ${token.hp}/${token.max_hp}<br>
                Position: (${token.x}, ${token.y})`;
        } else {
            info.classList.remove('show');
            info.innerHTML = '';
        }
    }

    _onTokenRightClick(token, e) {
        if (confirm(`Remove ${token.name || token.id}?`)) {
            this._api('remove_token', 'POST', { token_id: token.id }).then(() => {
                this._log(`🗑️ ${token.name || token.id} removed`, 'system');
                this.refreshState();
            });
        }
    }

    // --- Combat ---

    async startCombat() {
        const result = await this._api('start_combat', 'POST');
        if (result && result.success) {
            this._log('⚔️ Combat started!', 'combat');
            this._log(`Initiative: ${result.initiative.join(' → ')}`, 'system');
            await this.refreshState();
        } else {
            this._log(`Combat error: ${result.error}`, 'system');
        }
    }

    async endTurn() {
        const result = await this._api('end_turn', 'POST');
        if (result && result.success) {
            this._log(`⏭️ Turn ended. ${result.current_turn}'s turn.`, 'combat');
            await this.refreshState();
        } else {
            this._log(`Turn error: ${result.error}`, 'system');
        }
    }

    // --- UI updates ---

    _updateInitiative() {
        const list = document.getElementById('initiative-list');
        if (!this.state.combat_active) {
            list.innerHTML = '<div class="log-entry system">No combat active</div>';
            return;
        }

        list.innerHTML = this.state.initiative.map(tid => {
            const token = this.state.tokens.find(t => t.id === tid);
            if (!token) return '';
            const active = tid === this.state.turn ? ' active' : '';
            const hpPct = token.max_hp > 0 ? (token.hp / token.max_hp * 100) : 0;
            const hpClass = hpPct < 25 ? 'low' : hpPct < 50 ? 'mid' : '';
            return `<div class="initiative-entry${active}" onclick="ui.vtt.selectToken('${tid}')">
                <span>${token.name || tid}</span>
                <div class="hp-bar"><div class="hp-fill ${hpClass}" style="width:${hpPct}%"></div></div>
            </div>`;
        }).join('');
    }

    _log(message, type = 'system') {
        const log = document.getElementById('combat-log');
        const entry = document.createElement('div');
        entry.className = `log-entry ${type}`;
        const time = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
        entry.textContent = `[${time}] ${message}`;
        log.appendChild(entry);
        log.scrollTop = log.scrollHeight;
    }

    showToast(message) {
        const container = document.getElementById('toast-container');
        const toast = document.createElement('div');
        toast.className = 'toast';
        toast.textContent = message;
        container.appendChild(toast);
        setTimeout(() => toast.remove(), 3000);
    }
}

// Initialize when DOM is ready
let ui;
document.addEventListener('DOMContentLoaded', () => {
    ui = new UI();
});
