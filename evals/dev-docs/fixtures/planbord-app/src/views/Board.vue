<template>
  <main>
    <h1>{{ t("board.title") }}</h1>
    <button @click="newItem">{{ t("board.newItem") }}</button>
    <section v-for="col in columns" :key="col.id" class="column">
      <h2>{{ t("board.columns." + col.id) }} ({{ col.items.length }}/{{ col.wip }})</h2>
      <p v-if="col.items.length > col.wip" role="status">{{ t("board.wipExceeded", { column: t("board.columns." + col.id) }) }}</p>
      <article v-for="item in col.items" :key="item.id" class="card" draggable="true">
        <span class="label" :class="item.label"></span>
        {{ item.title }}
      </article>
    </section>
  </main>
</template>
