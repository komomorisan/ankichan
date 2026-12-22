<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { bridgeCommand } from "@tslib/bridgecommand";
    import { onMount } from "svelte";

    import Switch from "#lib/components/Switch.svelte";
    import TitledContainer from "#lib/components/TitledContainer.svelte";

    interface AddonEntry {
        id: string;
        name: string;
        enabled: boolean;
        version?: string;
        homepage?: string;
    }

    let addons: AddonEntry[] = [];
    let searchQuery = "";
    let selectedId: string | null = null;
    let loading = true;

    $: filteredAddons = addons.filter((a) =>
        a.name.toLowerCase().includes(searchQuery.trim().toLowerCase()),
    );
    $: selectedAddon = addons.find((a) => a.id === selectedId) ?? filteredAddons[0] ?? null;

    function toggleAddon(addon: AddonEntry): void {
        bridgeCommand(`addons:toggle:${addon.id}:${addon.enabled ? "1" : "0"}`);
    }

    function openConfig(addon: AddonEntry): void {
        bridgeCommand(`addons:config:${addon.id}`);
    }

    function deleteAddon(addon: AddonEntry): void {
        bridgeCommand(`addons:delete:${addon.id}`);
    }

    function getMoreAddons(): void {
        bridgeCommand("addons:get");
    }

    function checkUpdates(): void {
        bridgeCommand("addons:update");
    }

    onMount(async () => {
        try {
            const res = await fetch("/_anki/addons/menus");
            if (res.ok) {
                const data = await res.json();
                const actions = data?.menus?.Tools?.actions ?? [];
                addons = actions.map((act: { id: string; text: string; enabled?: boolean }) => ({
                    id: act.id,
                    name: act.text || act.id,
                    enabled: act.enabled ?? true,
                }));
                if (addons.length > 0) {
                    selectedId = addons[0].id;
                }
            }
        } catch {
            // Leave list empty when running standalone without addon host.
        } finally {
            loading = false;
        }
    });
</script>

<main class="addons-page">
    <div class="addons-layout">
        <section class="sidebar-card">
            <input
                type="text"
                class="search-input"
                placeholder="Filter add-ons…"
                bind:value={searchQuery}
            />

            {#if loading}
                <p class="empty-text">Loading add-ons…</p>
            {:else if filteredAddons.length === 0}
                <p class="empty-text">No add-ons found.</p>
            {:else}
                <ul class="addon-list">
                    {#each filteredAddons as addon (addon.id)}
                        <li>
                            <button
                                type="button"
                                class="addon-row"
                                class:selected={selectedAddon?.id === addon.id}
                                on:click={() => (selectedId = addon.id)}
                            >
                                <span class="addon-name">{addon.name}</span>
                                <span class="status-dot" class:enabled={addon.enabled}></span>
                            </button>
                        </li>
                    {/each}
                </ul>
            {/if}

            <div class="sidebar-actions">
                <button type="button" class="pill-btn primary" on:click={getMoreAddons}>
                    Get Add-ons…
                </button>
                <button type="button" class="pill-btn" on:click={checkUpdates}>
                    Check for Updates
                </button>
            </div>
        </section>

        <section class="detail-pane">
            {#if selectedAddon}
                <TitledContainer title={selectedAddon.name}>
                    <div class="detail-row">
                        <span class="detail-label">Enabled</span>
                        <Switch
                            id="addon-enabled-{selectedAddon.id}"
                            bind:value={selectedAddon.enabled}
                            on:input={() => toggleAddon(selectedAddon)}
                        />
                    </div>

                    {#if selectedAddon.version}
                        <div class="detail-row">
                            <span class="detail-label">Version</span>
                            <span class="version-pill">{selectedAddon.version}</span>
                        </div>
                    {/if}

                    <div class="detail-actions">
                        <button type="button" class="pill-btn" on:click={() => openConfig(selectedAddon)}>
                            Config
                        </button>
                        <button type="button" class="pill-btn danger" on:click={() => deleteAddon(selectedAddon)}>
                            Delete
                        </button>
                    </div>
                </TitledContainer>
            {:else}
                <div class="placeholder-card">Select an add-on to view details.</div>
            {/if}
        </section>
    </div>
</main>

<style lang="scss">
    .addons-page {
        max-width: 920px;
        margin: 1.5rem auto;
        padding: 0 1rem;
    }

    .addons-layout {
        display: grid;
        grid-template-columns: 300px 1fr;
        gap: 1.25rem;
        align-items: start;

        @media (max-width: 680px) {
            grid-template-columns: 1fr;
        }
    }

    .sidebar-card,
    .placeholder-card {
        background: var(--canvas-elevated);
        border: 1px solid var(--border-subtle);
        border-radius: var(--border-radius-medium, 16px);
        padding: 1rem;
        box-shadow:
            0 1px 2px rgba(0, 0, 0, 0.04),
            0 4px 16px rgba(0, 0, 0, 0.06);
    }

    .placeholder-card {
        color: var(--fg-subtle);
        text-align: center;
        padding: 2.5rem 1rem;
    }

    .search-input {
        width: 100%;
        box-sizing: border-box;
        margin-bottom: 0.75rem;
    }

    .addon-list {
        list-style: none;
        margin: 0 0 1rem;
        padding: 0;
        display: flex;
        flex-direction: column;
        gap: 2px;
    }

    .addon-row {
        width: 100%;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 0.5rem;
        padding: 0.5rem 0.75rem;
        border: none;
        border-radius: var(--border-radius, 10px);
        background: transparent;
        color: var(--fg);
        cursor: pointer;
        text-align: start;
        transition: background-color var(--transition, 180ms) ease;

        &:hover {
            background: var(--canvas-inset);
        }

        &.selected {
            background: var(--highlight-bg);
            color: var(--highlight-fg);
            font-weight: 600;
        }
    }

    .addon-name {
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
    }

    .status-dot {
        width: 8px;
        height: 8px;
        border-radius: 9999px;
        background: var(--fg-disabled);
        flex-shrink: 0;

        &.enabled {
            background: #2e7d32;
        }
    }

    .sidebar-actions,
    .detail-actions {
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
    }

    .detail-actions {
        margin-top: 1.25rem;
    }

    .detail-row {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0.65rem 0;
        border-bottom: 1px solid var(--border-subtle);
    }

    .detail-label {
        font-weight: 500;
    }

    .version-pill {
        font-size: 0.82rem;
        padding: 0.15rem 0.6rem;
        border-radius: var(--border-radius-large, 9999px);
        background: var(--canvas-inset);
        border: 1px solid var(--border-subtle);
        color: var(--fg-subtle);
    }

    .empty-text {
        text-align: center;
        color: var(--fg-subtle);
        padding: 1rem 0;
        margin: 0;
    }

    .pill-btn {
        appearance: none;
        border: 1px solid var(--border-subtle);
        background: var(--canvas-inset);
        color: var(--fg);
        font-weight: 500;
        font-size: 0.875rem;
        padding: 0.4rem 0.95rem;
        border-radius: var(--border-radius-large, 9999px);
        cursor: pointer;
        transition:
            background-color var(--transition, 180ms) ease,
            border-color var(--transition, 180ms) ease;

        &:hover {
            border-color: var(--border);
        }

        &.primary {
            background: var(--button-primary-bg);
            border-color: transparent;
            color: #fff;
        }

        &.danger {
            color: #c62828;
        }
    }
</style>
