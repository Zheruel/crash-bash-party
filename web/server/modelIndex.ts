import fs from 'node:fs';
import path from 'node:path';
import type { ServerResponse } from 'node:http';

/** List the models actually present in the local asset tree for the asset viewer. */
export function serveModelIndex(assets: string, res: ServerResponse) {
  const dir = path.join(assets, 'models');
  const ids = fs.existsSync(dir) ? fs.readdirSync(dir)
    .filter(name => /^\d{4}\.gltf$/.test(name)).map(name => Number(name.slice(0, 4))).sort((a, b) => a - b) : [];
  res.setHeader('Content-Type', 'application/json');
  res.end(JSON.stringify(ids));
}
