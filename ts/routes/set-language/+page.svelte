<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { bridgeCommand } from "@tslib/bridgecommand";

    import SearchInput from "#lib/components/SearchInput.svelte";

    export let languages: Array<{ code: string; name: string }> = [
        { code: "en_US", name: "English (US)" },
        { code: "de", name: "Deutsch" },
        { code: "es", name: "Español" },
        { code: "fr", name: "Français" },
        { code: "ja", name: "日本語" },
        { code: "hu", name: "Magyar" },
    ];
    let query = "";
    let selected = "en_US";

    $: filtered = languages.filter(
        (l) =>
            l.name.toLowerCase().includes(query.trim().toLowerCase()) ||
            l.code.toLowerCase().includes(query.trim().toLowerCase()),
    );

    function confirm(): void {
        bridgeCommand(`setLang:${selected}`);
    }
</script>

<main class="dialog-page">
    <section class="dialog-card">
        <h1>Choose Language</h1>
        <SearchInput bind:value={query} placeholder="Search languages…" />
        <ul class="list" role="listbox">
            {#each filtered as lang (lang.code)}
                <li>
                    <button type="button" class="row-btn" class:selected={selected === lang.code} on:click={() => (selected = lang.code)} on:dblclick={confirm}>
                        {lang.name}
                    </button>
                </li>
            {/each}
        </ul>
        <footer class="actions">
            <button type="button" class="pill-btn primary" on:click={confirm}>OK</button>
        </footer>
    </section>
</main>

<style lang="scss">
    .dialog-page { max-width: 440px; margin: 3rem auto; padding: 0 1rem; }
    .dialog-card { background: var(--canvas-elevated); border: 1px solid var(--border-subtle); border-radius: var(--border-radius-medium, 16px); padding: 1.5rem; display: flex; flex-direction: column; gap: 0.9rem; box-shadow: 0 8px 28px rgba(0, 0, 0, 0.08); }
    h1 { margin: 0; font-size: 1.25rem; font-weight: 600; }
    .list { list-style: none; margin: 0; padding: 0.35rem; background: var(--canvas-inset); border: 1px solid var(--border-subtle); border-radius: var(--border-radius, 10px); max-height: 240px; overflow: auto; }
    .row-btn { width: 100%; border: none; background: transparent; color: var(--fg); text-align: start; padding: 0.5rem 0.75rem; border-radius: 8px; cursor: pointer; &.selected { background: var(--highlight-bg); color: var(--highlight-fg); font-weight: 600; } }
    .actions { display: flex; justify-content: flex-end; }
    .pill-btn { border: none; background: var(--button-primary-bg); color: #fff; font-weight: 600; padding: 0.45rem 1.25rem; border-radius: var(--border-radius-large, 9999px); cursor: pointer; }
</style>
