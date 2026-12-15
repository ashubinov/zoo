import React from "react";
import Catalog from "../components/Catalog";

export default function Animals() {
  return <Catalog title="Животные" path="/animals" add="Добавить животное"
    fields={{ species: "Вид", name: "Кличка", enclosure: "Вольер" }}
    empty="Животных пока нет" editable />;
}
