import type ptBR from "./pt-BR";

/** Mesma forma do pt-BR com qualquer texto: o TypeScript recusa chave faltando ou sobrando nas traduções. */
type Shape<T> = T extends string ? string : T extends readonly (infer U)[] ? Shape<U>[] : { [K in keyof T]: Shape<T[K]> };
export type Translation = Shape<typeof ptBR>;
