<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import type { DeckTreeNode } from "@generated/anki/decks_pb";
    import {
        addDeck,
        deckTree,
        newDeck,
        removeDecks,
        renameDeck,
        setCurrentDeck,
        studiedToday,
    } from "@generated/backend";
    import { Grid } from "@svar-ui/svelte-grid";
    import type { IColumn } from "@svar-ui/svelte-grid";
    import { ContextMenu } from "@svar-ui/svelte-menu";
    import type { IMenuOption, IMenuOptionClick } from "@svar-ui/svelte-menu";
    import { Toolbar } from "@svar-ui/svelte-toolbar";
    import type { IToolbarItem } from "@svar-ui/svelte-toolbar";
    import { bridgeCommand } from "@tslib/bridgecommand";
    import { onMount } from "svelte";

    import TopToolbar from "#lib/components/TopToolbar.svelte";

    interface DeckGridRow {
        id: string;
        name: string;
        fullName: string;
        newCount: number;
        learnCount: number;
        reviewCount: number;
        open: boolean;
        data?: DeckGridRow[];
    }

    let rows: DeckGridRow[] = [];
    let studiedMessage = "";
    let errorMessage = "";

    const columns: IColumn[] = [
        { id: "name", header: "Deck", flexgrow: 1, treetoggle: true },
        { id: "newCount", header: "New", width: 80 },
        { id: "learnCount", header: "Learn", width: 80 },
        { id: "reviewCount", header: "Due", width: 80 },
    ];

    const menuOptions: IMenuOption[] = [
        { id: "options", text: "Options" },
        { id: "rename", text: "Rename" },
        { comp: "separator" },
        { id: "delete", text: "Delete" },
    ];

    function toGridRows(nodes: DeckTreeNode[]): DeckGridRow[] {
        return nodes.map((node) => {
            const parts = node.name.split("::");
            const children = node.children.length > 0 ? toGridRows(node.children) : undefined;
            return {
                id: node.deckId.toString(),
                name: parts[parts.length - 1],
                fullName: node.name,
                newCount: node.newCount,
                learnCount: node.learnCount,
                reviewCount: node.reviewCount,
                open: !node.collapsed,
                data: children,
            };
        });
    }

    async function loadDecks(): Promise<void> {
        errorMessage = "";
        try {
            const now = BigInt(Math.floor(Date.now() / 1000));
            const [tree, studied] = await Promise.all([
                deckTree({ now }),
                studiedToday({}, { alertOnError: false }).catch(() => null),
            ]);
            rows = toGridRows(tree.children);
            studiedMessage = studied?.val ?? "";
        } catch (err) {
            errorMessage = err instanceof Error ? err.message : String(err);
        }
    }

    async function openDeck(id: string): Promise<void> {
        try {
            await setCurrentDeck({ did: BigInt(id) });
            window.location.href = "/overview";
        } catch {
            bridgeCommand(`open:${id}`);
        }
    }

    async function createDeck(): Promise<void> {
        const name = window.prompt("New deck name:")?.trim();
        if (!name) return;
        try {
            const deck = await newDeck({});
            deck.name = name;
            await addDeck(deck);
            await loadDecks();
        } catch (err) {
            errorMessage = err instanceof Error ? err.message : String(err);
        }
    }

    async function handleMenuClick(ev: IMenuOptionClick): Promise<void> {
        const id = ev.context ? String(ev.context) : "";
        if (!id || !ev.option?.id) return;
        if (ev.option.id === "options") {
            window.location.href = `/deck-options/${id}`;
        } else if (ev.option.id === "rename") {
            const newName = window.prompt("Rename deck:")?.trim();
            if (!newName) return;
            await renameDeck({ deckId: BigInt(id), newName });
            await loadDecks();
        } else if (ev.option.id === "delete") {
            if (!window.confirm("Delete this deck and its cards?")) return;
            await removeDecks({ dids: [BigInt(id)] });
            await loadDecks();
        }
    }

    // Matches qt/aqt/deckbrowser.py drawLinks order and labels.
    const bottomItems: IToolbarItem[] = [
        { comp: "spacer" },
        { comp: "button", text: "Get Decks", handler: () => bridgeCommand("shared") },
        { comp: "button", text: "Create Deck", handler: createDeck },
        {
            comp: "button",
            text: "Import File",
            handler: () => (window.location.href = "/import-page"),
        },
        { comp: "spacer" },
    ];

    onMount(() => {
        loadDecks();
    });
</script>

<div class="page-shell">
    <TopToolbar active="decks" />

    <main class="page-body">
        {#if errorMessage}
            <p role="alert">{errorMessage}</p>
        {/if}

        <div class="grid-host">
            <ContextMenu options={menuOptions} at="point" onclick={handleMenuClick}>
                <Grid
                    tree={true}
                    data={rows}
                    {columns}
                    onselectrow={(ev: { id?: string | number }) => {
                        if (ev.id !== undefined) openDeck(String(ev.id));
                    }}
                />
            </ContextMenu>
        </div>

        {#if studiedMessage}
            <p class="studied-today">{studiedMessage}</p>
        {/if}
    </main>

    <Toolbar items={bottomItems} />
</div>

<style>
    .page-shell {
        height: 100%;
        display: flex;
        flex-direction: column;
    }

    .page-body {
        flex: 1;
        min-height: 0;
        display: flex;
        flex-direction: column;
        align-items: center;
        padding: 30px 15px 15px;
    }

    .grid-host {
        width: 100%;
        max-width: 560px;
        height: 320px;
    }

    .studied-today {
        margin: 30px 0;
        text-align: center;
        color: var(--wx-color-font-alt);
        font-size: var(--wx-font-size-sm);
    }
</style>
