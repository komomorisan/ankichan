<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { bridgeCommand } from "@tslib/bridgecommand";

    import SplitPane from "#lib/components/SplitPane.svelte";

    let code = "";
    export let output = "";

    function run(): void {
        bridgeCommand(`debug:exec:${code}`);
    }
</script>

<div class="shell">
    <header class="topbar">
        <h1>Debug Console</h1>
        <button type="button" class="pill-btn primary" on:click={run}>Run</button>
    </header>
    <div class="body">
        <SplitPane direction="vertical" ratio={0.5} minRatio={0.25} maxRatio={0.75}>
            <textarea slot="start" class="pane-card mono" bind:value={code} placeholder="Enter snippet…" spellcheck="false"></textarea>
            <pre slot="end" class="pane-card mono">{output || "Output will appear here."}</pre>
        </SplitPane>
    </div>
</div>

<style lang="scss">
    .shell { display: flex; flex-direction: column; height: 100vh; }
    .topbar { display: flex; justify-content: space-between; align-items: center; padding: 0.75rem 1rem; border-bottom: 1px solid var(--border-subtle); }
    h1 { margin: 0; font-size: 1.1rem; font-weight: 600; }
    .body { flex: 1; min-height: 0; padding: 0.75rem 1rem 1rem; }
    .pane-card { width: 100%; height: 100%; box-sizing: border-box; margin: 0; background: var(--canvas-elevated); border: 1px solid var(--border-subtle); border-radius: var(--border-radius-medium, 16px); padding: 0.85rem; }
    .mono { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 0.88rem; resize: none; color: var(--fg); overflow: auto; }
    .pill-btn { border: none; background: var(--button-primary-bg); color: #fff; font-weight: 600; padding: 0.4rem 1.25rem; border-radius: var(--border-radius-large, 9999px); cursor: pointer; }
</style>
