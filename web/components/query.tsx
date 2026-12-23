"use client";
// Filters live in the address, so that any filtered view can be shared or bookmarked.

import { useSearchParams } from "next/navigation";
import { type ComponentType, Suspense } from "react";
import { address } from "@/core/format.ts";
import type { Values } from "@/core/types.ts";

/** Replace the filters in the address. Empty ones are left out. */
export const setQuery = (values: Values) =>
  window.history.replaceState(null, "", address(window.location.pathname, Object.fromEntries(Object.entries(values).filter(([, v]) => v))));

type WithValues = { query: Values };

function Read<P extends WithValues>({ View, props }: { View: ComponentType<P>; props: Omit<P, "query"> }) {
  return <View {...({ ...props, query: Object.fromEntries(useSearchParams()) } as P)} />;
}

/** Gives a view the filters from the address. Pages are built in advance without filters, which is what search engines see. */
export const withQuery = <P extends WithValues>(View: ComponentType<P>) => function WithQuery(props: Omit<P, "query">) {
  return <Suspense fallback={<View {...({ ...props, query: {} } as P)} />}><Read View={View} props={props} /></Suspense>;
};
