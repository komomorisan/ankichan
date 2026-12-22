<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { bridgeCommand } from "@tslib/bridgecommand";

    export let active: "decks" | "add" | "browse" | "stats" | "sync" | "" = "decks";
    export let syncPending = false;

    const links: Array<{ id: typeof active; label: string; cmd: string; href?: string }> = [
        { id: "decks", label: "Decks", cmd: "decks", href: "/deck-browser" },
        { id: "add", label: "Add", cmd: "add" },
        { id: "browse", label: "Browse", cmd: "browse" },
        { id: "stats", label: "Stats", cmd: "stats", href: "/graphs" },
        { id: "sync", label: "Sync", cmd: "sync" },
    ];

    function handleClick(link: (typeof links)[number], event: MouseEvent): void {
        if (!link.href) {
            event.preventDefault();
            bridgeCommand(link.cmd);
        }
    }
</script>

<header class="top-toolbar-shell">
    <div class="tray left-tray">
        <slot name="left" />
    </div>

    <nav class="toolbar-pill" aria-label="Main navigation">
        {#each links as link (link.id)}
            {#if link.href}
                <a
                    href={link.href}
                    class="toolbar-item"
                    class:active={active === link.id}
                    class:sync-pending={link.id === "sync" && syncPending}
                    on:click={(e) => handleClick(link, e)}
                >
                    {link.label}
                </a>
            {:else}
                <button
                    type="button"
                    class="toolbar-item"
                    class:active={active === link.id}
                    class:sync-pending={link.id === "sync" && syncPending}
                    on:click={(e) => handleClick(link, e)}
                >
                    {link.label}
                </button>
            {/if}
        {/each}
    </nav>

    <div class="tray right-tray">
        <slot name="right" />
    </div>
</header>

<style lang="scss">
    .top-toolbar-shell {
        display: grid;
        grid-template-columns: 1fr auto 1fr;
        align-items: center;
        padding: 0.5rem 1rem;
        position: sticky;
        top: 0;
        z-index: 60;
        background: color-mix(in srgb, var(--canvas) 82%, transparent);
        backdrop-filter: blur(var(--blur, 20px));
        -webkit-backdrop-filter: blur(var(--blur, 20px));
        border-bottom: 1px solid var(--border-subtle);
    }

    .tray {
        display: flex;
        align-items: center;
        gap: 0.35rem;
    }

    .left-tray {
        justify-self: start;
    }

    .right-tray {
        justify-self: end;
    }

    .toolbar-pill {
        display: inline-flex;
        align-items: center;
        gap: 2px;
        padding: 4px;
        border-radius: var(--border-radius-large, 9999px);
        background: var(--canvas-elevated);
        border: 1px solid var(--border-subtle);
        box-shadow:
            0 1px 3px rgba(0, 0, 0, 0.06),
            0 4px 12px rgba(0, 0, 0, 0.06);
    }

    .toolbar-item {
        appearance: none;
        border: none;
        background: transparent;
        color: var(--fg);
        text-decoration: none;
        font-weight: 600;
        font-size: 0.9rem;
        padding: 0.35rem 0.9rem;
        border-radius: var(--border-radius-large, 9999px);
        cursor: pointer;
        white-space: nowrap;
        transition:
            background-color var(--transition, 180ms) ease,
            color var(--transition, 180ms) ease,
            transform 120ms ease;

        &:hover {
            background: var(--canvas-inset);
        }

        &:active {
            transform: scale(0.97);
        }

        &.active {
            background: var(--button-primary-bg);
            color: #fff;
        }

        &.sync-pending {
            color: var(--fg-link);
        }
    }
</style>
