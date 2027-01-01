#!/usr/bin/env node
// Browsers for tests that start one with Puppeteer, beside a worker of hopper, which can't start one itself. This file has two sides:
// - hopper runs it without options, as `test_environment.command` in hopper.json: it waits for requests and starts the browsers. It runs in a
//   copy of main, behind walls: nothing here can reach the internet or the owner's files.
// - The tests find it where they look for a browser, and Puppeteer runs it with a browser's options: it asks the first side for one, and says
//   what that one says. The browser is there for this test alone, and ends with it.
import { spawn } from 'node:child_process';
import console from 'node:console';
import { accessSync, constants, mkdtempSync, rmSync, statSync } from 'node:fs';
import { connect, createServer } from 'node:net';
import { join } from 'node:path';
import process from 'node:process';

// Change these two. The first is the headless shell, with its full path: HOME isn't the owner's here, so ~ doesn't work, and Chrome itself
// doesn't start behind walls. Its folder belongs in `tools` in hopper.json. The second is the variable that names the browser for the tests.
const BROWSER = '/Users/you/.cache/puppeteer/chrome-headless-shell/mac_arm-147.0.7727.57/chrome-headless-shell-mac-arm64/chrome-headless-shell';
const VARIABLE = 'PUPPETEER_EXECUTABLE_PATH';

const options = process.argv.slice(2);
if (options.length) ask();
else serve();

function ask() {
  const line = connect(Number(process.env.TEST_BROWSER_PORT), '127.0.0.1', () => line.write(`${JSON.stringify(options)}\n`));
  line.on('error', (e) => {
    console.error(`no browser: ${e.message}`);
    process.exitCode = 1;
  });
  line.pipe(process.stderr);
}

function serve() {
  try {
    accessSync(BROWSER, constants.X_OK);
    if (!statSync(BROWSER).isFile()) throw new Error('a folder');
  } catch {
    console.error(`${BROWSER} isn't there, or isn't a program that can be run`);
    process.exit(1);
  }
  createServer((line) => {
    line.on('error', () => {}); // a test may be stopped at any time
    let request = '';
    line.setEncoding('utf8').on('data', (part) => {
      request += part;
      if (!request.endsWith('\n')) return;
      line.removeAllListeners('data').resume(); // so that its end is still noticed
      try {
        start(line, JSON.parse(request).filter((x) => !x.startsWith('--user-data-dir=')));
      } catch (e) {
        line.end(`no browser: ${e.message}\n`); // such as when it wasn't the other side that asked
      }
    });
  }).listen(Number(process.env.PORT), '127.0.0.1', () => {
    console.log(`TEST_BROWSER_PORT=${process.env.PORT}`);
    console.log(`${VARIABLE}=scripts/test-browser.mjs`); // from the root of the project, where the tests are run
    console.log('ready');
  });
}

function start(line, asked) {
  // Puppeteer names a folder of the worker, which is closed to this side. Chrome can't set up walls of its own inside these: without
  // --no-sandbox it ends at once
  const own = mkdtempSync(join(process.env.TMPDIR, 'browser-'));
  const browser = spawn(BROWSER, [`--user-data-dir=${own}`, '--no-sandbox', ...asked], {
    env: { ...process.env, TMPDIR: own, MAC_CHROMIUM_TMPDIR: own }, // without the last one, each download is canceled
    stdio: ['ignore', 'ignore', 'pipe'],
  });
  browser.stderr.pipe(line);
  browser.on('error', (e) => line.end(`no browser: ${e.message}\n`));
  browser.on('close', () => rmSync(own, { recursive: true, force: true, maxRetries: 5 }));
  line.on('close', () => browser.kill('SIGKILL'));
}
