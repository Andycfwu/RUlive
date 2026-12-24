// Only permit numbered break loops. Other new services require scope review.
export const seasonal = (name: string) =>
  /^(Winter|Summer|Spring|Fall)( Break)? [12]$/.test(name);
