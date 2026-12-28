import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { load as parseYaml } from 'js-yaml';
import { z } from 'zod';

function load<T>(file: string, schema: z.ZodType<T>): T {
  const path = resolve(process.cwd(), 'src/content', file);
  return schema.parse(parseYaml(readFileSync(path, 'utf8')));
}

export const site = load(
  'site.yaml',
  z.object({
    name: z.string(),
    role: z.string(),
    location: z.string(),
    url: z.url(),
    about: z.string(),
    github: z.string(),
    email: z.string(),
    youtube: z.url(),
    links: z.array(z.object({ label: z.string(), url: z.url() })),
  }),
);

export const projects = load(
  'projects.yaml',
  z.object({
    projects: z.array(
      z.object({
        repo: z.string(),
        title: z.string(),
        icon: z.string(),
        blurb: z.string(),
        url: z.url().optional(),
      }),
    ),
  }),
).projects;
