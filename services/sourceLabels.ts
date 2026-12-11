// Provenance remains intact in the API; show a readable policy reference instead
// of internal corpus IDs and evidence-type codes in the chat.
export function sourceLabel(id: string, language: string, index: number): string {
  const match = /^demo-kb-(\d+)$/.exec(id);
  if (match) {
    const number = Number(match[1]);
    return language === 'en' ? `Policy ${number}` : `السياسة ${number}`;
  }
  return language === 'en' ? `Reference ${index + 1}` : `المرجع ${index + 1}`;
}
