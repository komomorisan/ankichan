<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { bridgeCommand } from "@tslib/bridgecommand";

    import SearchInput from "#lib/components/SearchInput.svelte";

    export let decks: string[] = ["Default"];
    let query = "";
    let selected = decks[0] ?? "";

    $: filtered = decks.filter((d) => d.toLowerCase().includes(query.trim().toLowerCase()));

    function choose(): void {
        if (selected) bridgeCommand(`studyDeck:${selected}`);
    }
</script>

<main class="dialog-page">
    <section class="dialog-card">
        <h1>Study Deck</h1>
        <SearchInput bind:value={query} placeholder="Filter decks…" />
        <ul class="list" role="listbox">
            {#each filtered as deck (deck)}
                <li>
                    <button type="button" class="row-btn" class:selected={selected === deck} on:click={() => (selected = deck)} on:dblclick={choose}>
                        {deck}
                    </button>
                </li>
            {/each}
        </ul>
        <footer class="actions">
            <button type="button" class="pill-btn" on:click={() => bridgeCommand("close")}>Cancel</button>
            <button type="button" class="pill-btn primary" on:click={choose}>Choose</button>
        </footer>
    </section>
</main>

<style lang="scss">
    .dialog-page { max-width: 460px; margin: 2.5rem auto; padding: 0 1rem; }
    .dialog-card { background: var(--canvas-elevated); border: 1px solid var(--border-subtle); border-radius: var(--border-radius-medium, 16px); padding: 1.5rem; display: flex; flex-direction: column; gap: 0.9rem; box-shadow: 0 8px 28px rgba(0, 0, 0, 0.08); }
    h1 { margin: 0; font-size: 1.25rem; font-weight: 600; }
    .list { list-style: none; margin: 0; padding: 0.35rem; background: var(--canvas-inset); border: 1px solid var(--border-subtle); border-radius: var(--border-radius, 10px); max-height: 260px; overflow: auto; }
    .row-btn { width: 100%; border: none; background: transparent; color: var(--fg); text-align: start; padding: 0.5rem 0.75rem; border-radius: 8px; cursor: pointer; &.selected { background: var(--highlight-bg); color: var(--highlight-fg); font-weight: 600; } }
    .actions { display: flex; justify-content: flex-end; gap: 0.5rem; }
    .pill-btn { border: 1px solid var(--border-subtle); background: var(--canvas-inset); color: var(--fg); font-weight: 500; padding: 0.45rem 1.15rem; border-radius: var(--border-radius-large, 9999px); cursor: pointer; &.primary { background: var(--button-primary-bg); border-color: transparent; color: #fff; } }
</style>
