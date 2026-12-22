<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { bridgeCommand } from "@tslib/bridgecommand";

    import SplitPane from "#lib/components/SplitPane.svelte";

    export let configJson = "{\n}";
    export let helpText = "Edit JSON configuration for this add-on.";

    function save(): void {
        bridgeCommand(`addonConfig:save:${configJson}`);
    }
</script>

<div class="shell">
    <header class="topbar">
        <h1>Add-on Configuration</h1>
        <div class="actions">
            <button type="button" class="pill-btn" on:click={() => bridgeCommand("close")}>Cancel</button>
            <button type="button" class="pill-btn primary" on:click={save}>OK</button>
        </div>
    </header>
    <div class="body">
        <SplitPane ratio={0.55} minRatio={0.3} maxRatio={0.8}>
            <textarea slot="start" class="pane-card code" bind:value={configJson} spellcheck="false"></textarea>
            <div slot="end" class="pane-card help">{helpText}</div>
        </SplitPane>
    </div>
</div>

<style lang="scss">
    .shell { display: flex; flex-direction: column; height: 100vh; }
    .topbar { display: flex; justify-content: space-between; align-items: center; padding: 0.75rem 1rem; border-bottom: 1px solid var(--border-subtle); }
    h1 { margin: 0; font-size: 1.1rem; font-weight: 600; }
    .actions { display: flex; gap: 0.5rem; }
    .body { flex: 1; min-height: 0; padding: 0.75rem 1rem 1rem; }
    .pane-card { width: 100%; height: 100%; box-sizing: border-box; background: var(--canvas-elevated); border: 1px solid var(--border-subtle); border-radius: var(--border-radius-medium, 16px); padding: 0.85rem; }
    .code { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 0.9rem; resize: none; color: var(--fg); outline: none; }
    .help { color: var(--fg-subtle); white-space: pre-wrap; overflow: auto; }
    .pill-btn { border: 1px solid var(--border-subtle); background: var(--canvas-inset); color: var(--fg); font-weight: 500; padding: 0.4rem 1.1rem; border-radius: var(--border-radius-large, 9999px); cursor: pointer; &.primary { background: var(--button-primary-bg); border-color: transparent; color: #fff; } }
</style>
