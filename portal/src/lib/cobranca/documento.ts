/** CPF ou CNPJ: conferência feita no aparelho; nada aqui guarda o número. */

const CPF = /^(\d{11}|\d{3}\.\d{3}\.\d{3}-\d{2})$/;
// O CNPJ aceita letras nas 12 primeiras posições desde julho de 2026.
const CNPJ =
  /^([0-9A-Z]{12}\d{2}|[0-9A-Z]{2}\.[0-9A-Z]{3}\.[0-9A-Z]{3}\/[0-9A-Z]{4}-\d{2})$/;

/** Dígito verificador pelo módulo 11; o peso volta a 2 depois de `maxWeight`. */
function checkDigit(base: string, maxWeight: number): number {
  let sum = 0;
  for (let index = 0; index < base.length; index += 1) {
    const value = base.charCodeAt(base.length - 1 - index) - 48;
    sum += value * (2 + (index % (maxWeight - 1)));
  }
  const rest = sum % 11;
  return rest < 2 ? 0 : 11 - rest;
}

function hasValidDigits(digits: string, maxWeight: number): boolean {
  if (/^(.)\1*$/.test(digits)) return false;
  const base = digits.slice(0, -2);
  const first = checkDigit(base, maxWeight);
  const second = checkDigit(`${base}${first}`, maxWeight);
  return digits.endsWith(`${first}${second}`);
}

/** O número sem pontuação, pronto para envio, ou `null` se não confere. */
export function parseDocument(input: string): string | null {
  const text = input.trim().toUpperCase();
  const isCpf = CPF.test(text);
  if (!isCpf && !CNPJ.test(text)) return null;
  const digits = text.replace(/[./-]/g, "");
  // No CPF o peso cresce sem voltar; no CNPJ vai até 9.
  return hasValidDigits(digits, isCpf ? 11 : 9) ? digits : null;
}
