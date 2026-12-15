import React from "react";
import Catalog from "../components/Catalog";

export default function Feeds() {
  return <Catalog title="Корма" path="/feeds" add="Добавить корм"
    fields={{ name: "Название", unit: "Единица измерения" }}
    empty="Кормов пока нет" />;
}
