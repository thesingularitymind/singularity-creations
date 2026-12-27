precision highp float;
uniform float uT;
uniform vec2 uR;
void main() {
  vec2 uv = gl_FragCoord.xy / uR;
  vec3 col = vec3(0.6 + 0.2*sin(uT), 0.3, 0.05);
  gl_FragColor = vec4(col, 1.0);
}