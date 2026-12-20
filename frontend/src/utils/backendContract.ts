/** A backend is compatible only when it reports exactly the contract version this frontend was built for. */
export function isCompatibleBackend(reported: number | null | undefined, expected: number) {
  return reported === expected;
}
