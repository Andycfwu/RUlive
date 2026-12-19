// The package root resolves to CommonJS in Node and ESM in Next.
// Use the same decoder in both test and browser builds.
declare module "@googlemaps/polyline-codec/dist/index.esm.js" {
  export { decode, encode } from "@googlemaps/polyline-codec";
}
