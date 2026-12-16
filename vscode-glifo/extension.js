const vscode = require('vscode');

function getGlifoCommand() {
  const config = vscode.workspace.getConfiguration('glifo');
  return config.get('commandPath') || 'glifo';
}

function getActiveGlifoFile() {
  const editor = vscode.window.activeTextEditor;
  if (!editor) {
    vscode.window.showErrorMessage('No hay un archivo activo.');
    return null;
  }
  const doc = editor.document;
  if (!['glifo', 'lumbre'].includes(doc.languageId) && !doc.fileName.endsWith('.glf') && !doc.fileName.endsWith('.lum')) {
    vscode.window.showErrorMessage('El archivo activo no es .glf/.lum');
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
  const runCmd = vscode.commands.registerCommand('glifo.runFile', () => {
    const file = getActiveGlifoFile();
    if (!file) return;
    const glifo = getGlifoCommand();
    const cmd = `${glifo} ejecutar "${file}"`;
    runInTerminal(cmd, 'Glifo');
  });

  const verifyCmd = vscode.commands.registerCommand('glifo.verifyFile', () => {
    const file = getActiveGlifoFile();
    if (!file) return;
    const glifo = getGlifoCommand();
    const cmd = `${glifo} verificar "${file}"`;
    runInTerminal(cmd, 'Glifo');
  });

  context.subscriptions.push(runCmd, verifyCmd);
}

function deactivate() {}

module.exports = { activate, deactivate };
