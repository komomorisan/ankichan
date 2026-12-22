<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { getNotetypeNamesAndCounts, removeNotetype } from "@generated/backend";
    import { bridgeCommand } from "@tslib/bridgecommand";
    import { onMount } from "svelte";

    import SearchInput from "#lib/components/SearchInput.svelte";

    export let notetypes: Array<{ id: string; name: string; notes: number }> = [];
    let query = "";
    let selectedId = notetypes[0]?.id ?? "";

    $: filtered = notetypes.filter((n) =>
        n.name.toLowerCase().includes(query.trim().toLowerCase()),
    );

    async function loadNotetypes(): Promise<void> {
        try {
            const resp = await getNotetypeNamesAndCounts({});
            notetypes = resp.entries.map((e) => ({
                id: e.id.toString(),
                name: e.name,
                notes: e.useCount,
            }));
            if (!selectedId && notetypes.length > 0) {
                selectedId = notetypes[0].id;
            }
        } catch {
            // Leave existing list untouched if backend is unavailable.
        }
    }

    async function action(cmd: string): Promise<void> {
        if (cmd === "fields") {
            window.location.href = "/fields";
            return;
        }
        if (cmd === "cards") {
            window.location.href = "/card-templates";
            return;
        }
        if (cmd === "delete" && selectedId) {
            if (!window.confirm("Delete the selected note type?")) return;
            await removeNotetype({ ntid: BigInt(selectedId) });
            selectedId = "";
            await loadNotetypes();
            return;
        }
        bridgeCommand(`notetypes:${cmd}:${selectedId}`);
    }

    onMount(() => {
        loadNotetypes();
    });
</script>

<main class="dialog-page">
    <section class="dialog-card">
        <h1>Manage Note Types</h1>
        <SearchInput bind:value={query} placeholder="Filter note types…" />

        <div class="layout">
            <ul class="list" role="listbox">
                {#if filtered.length === 0}
                    <li class="empty">No note types loaded.</li>
                {:else}
                    {#each filtered as nt (nt.id)}
                        <li>
                            <button
                                type="button"
                                class="row-btn"
                                class:selected={selectedId === nt.id}
                                on:click={() => (selectedId = nt.id)}
                            >
                                <span>{nt.name}</span>
                                <span class="badge">{nt.notes}</span>
                            </button>
                        </li>
                    {/each}
                {/if}
            </ul>

            <div class="side-actions">
                <button type="button" class="pill-btn primary" on:click={() => action("add")}>Add</button>
                <button type="button" class="pill-btn" on:click={() => action("rename")}>Rename</button>
                <button type="button" class="pill-btn" on:click={() => action("fields")}>Fields</button>
                <button type="button" class="pill-btn" on:click={() => action("cards")}>Cards</button>
                <button type="button" class="pill-btn" on:click={() => action("options")}>Options</button>
                <button type="button" class="pill-btn danger" on:click={() => action("delete")}>Delete</button>
            </div>
        </div>
    </section>
</main>

<style lang="scss">
    .dialog-page { max-width: 680px; margin: 2rem auto; padding: 0 1rem; }
    .dialog-card {
        background: var(--canvas-elevated);
        border: 1px solid var(--border-subtle);
        border-radius: var(--border-radius-medium, 16px);
        padding: 1.5rem;
        display: flex;
        flex-direction: column;
        gap: 1rem;
        box-shadow: 0 8px 28px rgba(0, 0, 0, 0.08);
    }
    h1 { margin: 0; font-size: 1.25rem; font-weight: 600; }
    .layout { display: grid; grid-template-columns: 1fr 140px; gap: 1rem; align-items: start; }
    .list {
        list-style: none;
        margin: 0;
        padding: 0.35rem;
        background: var(--canvas-inset);
        border: 1px solid var(--border-subtle);
        border-radius: var(--border-radius, 10px);
        min-height: 220px;
    }
    .row-btn {
        width: 100%;
        display: flex;
        justify-content: space-between;
        align-items: center;
        border: none;
        background: transparent;
        color: var(--fg);
        padding: 0.5rem 0.75rem;
        border-radius: 8px;
        cursor: pointer;
        &.selected { background: var(--highlight-bg); color: var(--highlight-fg); font-weight: 600; }
    }
    .badge {
        font-size: 0.75rem;
        padding: 0.1rem 0.5rem;
        border-radius: 9999px;
        background: var(--canvas-elevated);
        color: var(--fg-subtle);
    }
    .empty { color: var(--fg-subtle); text-align: center; padding: 2rem 0.5rem; }
    .side-actions { display: flex; flex-direction: column; gap: 0.45rem; }
    .pill-btn {
        border: 1px solid var(--border-subtle);
        background: var(--canvas-inset);
        color: var(--fg);
        font-weight: 500;
        padding: 0.45rem 0.9rem;
        border-radius: var(--border-radius-large, 9999px);
        cursor: pointer;
        &.primary { background: var(--button-primary-bg); border-color: transparent; color: #fff; }
        &.danger { color: #c62828; }
    }
</style>
