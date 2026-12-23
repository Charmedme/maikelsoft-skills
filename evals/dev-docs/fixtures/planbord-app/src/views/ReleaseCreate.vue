<template>
  <form @submit.prevent="publish">
    <h1>{{ t("release.create") }}</h1>
    <label>{{ t("release.name") }} <input v-model="name" /></label>
    <fieldset>
      <legend>{{ t("release.pickItems") }}</legend>
      <label v-for="item in doneItems" :key="item.id"><input type="checkbox" v-model="picked" :value="item.id" /> {{ item.title }}</label>
    </fieldset>
    <label>{{ t("release.mergeMethod") }}
      <select v-model="method">
        <option value="squash">{{ t("release.methods.squash") }}</option>
        <option value="merge">{{ t("release.methods.merge") }}</option>
        <option value="rebase">{{ t("release.methods.rebase") }}</option>
      </select>
    </label>
    <button type="submit">{{ t("release.publish") }}</button>
  </form>
</template>
