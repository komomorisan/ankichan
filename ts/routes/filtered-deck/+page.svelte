<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { Button, Checkbox, Field, Select, Text } from "@svar-ui/svelte-core";
    import { bridgeCommand } from "@tslib/bridgecommand";

    let name = "Filtered Deck";
    let search = "is:due";
    let limit: string | number = 100;
    let order: string | number = "random";
    let enableSecond = false;
    let search2 = "";
    let limit2: string | number = 20;
    let order2: string | number = "random";
    let reschedule = true;
    let allowEmpty = false;

    const orderOptions = [
        { id: "random", label: "Random" },
        { id: "oldest", label: "Oldest seen first" },
        { id: "increasing", label: "Increasing intervals" },
        { id: "decreasing", label: "Decreasing intervals" },
        { id: "lapses", label: "Most lapses" },
        { id: "added", label: "Order added" },
        { id: "due", label: "Order due" },
    ];

    function build(): void {
        bridgeCommand(
            `filteredDeck:build:${JSON.stringify({
                name,
                search,
                limit: Number(limit),
                order,
                enableSecond,
                search2,
                limit2: Number(limit2),
                order2,
                reschedule,
                allowEmpty,
            })}`,
        );
    }
</script>

<main class="fd-page">
    <div class="fd-form">
        <Field label="Name">
            <Text bind:value={name} />
        </Field>

        <section class="fd-group">
            <Field label="Search">
                <Text bind:value={search} />
            </Field>

            <div class="fd-row">
                <Field label="Limit to">
                    <Text type="number" bind:value={limit} />
                </Field>
                <Field label="Cards selected by">
                    <Select options={orderOptions} bind:value={order} />
                </Field>
            </div>
        </section>

        <Checkbox label="Enable second filter" bind:value={enableSecond} />

        {#if enableSecond}
            <section class="fd-group">
                <Field label="Search 2">
                    <Text bind:value={search2} />
                </Field>

                <div class="fd-row">
                    <Field label="Limit to">
                        <Text type="number" bind:value={limit2} />
                    </Field>
                    <Field label="Cards selected by">
                        <Select options={orderOptions} bind:value={order2} />
                    </Field>
                </div>
            </section>
        {/if}

        <Checkbox
            label="Reschedule cards based on my answers in this deck"
            bind:value={reschedule}
        />
        <Checkbox
            label="Create/update this deck even if empty"
            bind:value={allowEmpty}
        />

        <Button
            type="link"
            onclick={() => bridgeCommand("filteredDeck:excluded")}
        >
            Show any excluded cards
        </Button>
    </div>

    <footer class="fd-footer">
        <Button onclick={() => bridgeCommand("help:filtered")}>Help</Button>
        <div class="spacer"></div>
        <Button onclick={() => bridgeCommand("close")}>Cancel</Button>
        <Button type="primary" onclick={build}>Build</Button>
    </footer>
</main>

<style>
    .fd-page {
        height: 100%;
        max-width: 526px;
        margin: 0 auto;
        padding: 16px;
        box-sizing: border-box;
        display: flex;
        flex-direction: column;
        gap: 12px;
    }

    .fd-form {
        flex: 1;
        display: flex;
        flex-direction: column;
        gap: 10px;
        overflow: auto;
    }

    .fd-group {
        display: flex;
        flex-direction: column;
        gap: 8px;
        padding: 10px;
        border: var(--wx-border);
        border-radius: var(--wx-border-radius);
    }

    .fd-row {
        display: grid;
        grid-template-columns: 110px 1fr;
        gap: 10px;
    }

    .fd-footer {
        display: flex;
        align-items: center;
        gap: 8px;
        padding-top: 8px;
        border-top: var(--wx-border);
    }

    .spacer {
        flex: 1;
    }
</style>
