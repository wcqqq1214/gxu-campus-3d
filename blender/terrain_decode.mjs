// Decode one terrain primitive with the same WASM and Float32 path as DRACOLoader.
import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';

const asset = (name) => new URL('../public/draco/' + name, import.meta.url);
const scope = {};
runInNewContext(readFileSync(asset('draco_wasm_wrapper.js'), 'utf8'), scope);
const draco = await scope.DracoDecoderModule({
  wasmBinary: readFileSync(asset('draco_decoder.wasm')),
});
const decoder = new draco.Decoder();
const mesh = new draco.Mesh();
const data = readFileSync(0);
const status = decoder.DecodeArrayToMesh(data, data.length, mesh);
if (!status.ok()) throw new Error(status.error_msg());

// Wire layout for terrain_normals.decode: vertex count, P/N/UV, triangle indices.
// Copy each array before reusing the WASM heap; stdout writes asynchronously.
const count = mesh.num_points();
process.stdout.write(new Uint8Array(Uint32Array.of(count).buffer));
function emit(bytes, read) {
  const ptr = draco._malloc(bytes);
  if (!read(ptr)) throw new Error('Failed to read terrain geometry');
  process.stdout.write(
    new Uint8Array(draco.HEAPF32.buffer, ptr, bytes).slice(),
  );
  draco._free(ptr);
}

for (const id of process.argv.slice(2)) {
  const attribute = decoder.GetAttributeByUniqueId(mesh, Number(id));
  const bytes = count * attribute.num_components() * 4;
  emit(bytes, (ptr) =>
    decoder.GetAttributeDataArrayForAllPoints(
      mesh,
      attribute,
      draco.DT_FLOAT32,
      bytes,
      ptr,
    ),
  );
}
const bytes = mesh.num_faces() * 3 * 4;
emit(bytes, (ptr) => decoder.GetTrianglesUInt32Array(mesh, bytes, ptr));
draco.destroy(mesh);
draco.destroy(decoder);
