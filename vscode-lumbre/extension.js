const vscode = require('vscode');
const path = require('path');

function getLumbreCommand() {
  const config = vscode.workspace.getConfiguration('lumbre');
  return config.get('commandPath') || 'lumbre';
}

function getActiveLumFile() {
  const editor = vscode.window.activeTextEditor;
  if (!editor) {
    vscode.window.showErrorMessage('No hay un archivo activo.');
    return null;
  }
  const doc = editor.document;
  if (doc.languageId !== 'lumbre' && !doc.fileName.endsWith('.lum')) {
    vscode.window.showErrorMessage('El archivo activo no es .lum');
    return null;
  }
  if (doc.isDirty) {
    doc.save();
  }
  return doc.fileName;
}

function runInTerminal(cmd, name) {
  let terminal = vscode.window.terminals.find(t => t.name === name);
  if (!terminal) {
    terminal = vscode.window.createTerminal(name);
  }
  terminal.show(true);
  terminal.sendText(cmd);
}

function activate(context) {
  const runCmd = vscode.commands.registerCommand('lumbre.runFile', () => {
    const file = getActiveLumFile();
    if (!file) return;
    const lumbre = getLumbreCommand();
    const cmd = `${lumbre} ejecutar "${file}"`;
    runInTerminal(cmd, 'Lumbre');
  });

  const verifyCmd = vscode.commands.registerCommand('lumbre.verifyFile', () => {
    const file = getActiveLumFile();
    if (!file) return;
    const lumbre = getLumbreCommand();
    const cmd = `${lumbre} verificar "${file}"`;
    runInTerminal(cmd, 'Lumbre');
  });

  context.subscriptions.push(runCmd, verifyCmd);
}

function deactivate() {}

module.exports = { activate, deactivate };
