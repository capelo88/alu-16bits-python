"""
alu.py -- ALU de 16 bits (simulación en Python)

Operaciones soportadas (ALU_ctrl):
  0b000 -> ADD
  0b001 -> SUB  (usado por CMP)
  0b010 -> AND
  0b011 -> OR
  0b100 -> PASS A (MOV)
  0b101-0b111 -> devuelve 0

Salidas:
  result: entero 0..0xFFFF (16 bits)
  flags: dict con 'Z' (zero), 'N' (negative/sign), 'V' (overflow)
  
Cómo usar: crear ALU, llamar a alu.compute(opcode, A, B)
"""

MASK16 = 0xFFFF
MSB = 1 << 15

def to_signed16(x):
    """Interpreta x (0..0xFFFF) como entero con signo 16-bit."""
    x &= MASK16
    return x - 0x10000 if x & MSB else x

def to_unsigned16(x):
    """Reduce x a 16 bits (0..0xFFFF)."""
    return x & MASK16

class ALU16:
    def __init__(self):
        self.result = 0       # 16-bit unsigned
        self.flags = {'Z':0, 'N':0, 'V':0}

    def _set_flags_from_result(self, res16, overflow=None, op_is_arith=False):
        """Actualiza Z y N desde res16; V si se pasa (None -> no cambiar)."""
        res16 = res16 & MASK16
        self.flags['Z'] = 1 if res16 == 0 else 0
        self.flags['N'] = 1 if (res16 & MSB) != 0 else 0
        if overflow is not None:
            self.flags['V'] = 1 if overflow else 0
        else:
            # If operation is arithmetic and overflow not provided, keep V=0
            if not op_is_arith:
                self.flags['V'] = 0

    def _overflow_add(self, a_u, b_u, r_u):
        """Detecta overflow en suma (two's complement).
        Fórmula: V = (A15 & B15 & ~R15) | (~A15 & ~B15 & R15)
        Entradas: a_u,b_u,r_u en formato unsigned 16-bit.
        """
        a15 = (a_u & MSB) != 0
        b15 = (b_u & MSB) != 0
        r15 = (r_u & MSB) != 0
        return (a15 and b15 and not r15) or (not a15 and not b15 and r15)

    def _overflow_sub(self, a_u, b_u, r_u):
        """Detecta overflow en resta A - B (two's complement).
        Fórmula: V = (A15 & ~B15 & ~R15) | (~A15 & B15 & R15)
        (equivalente a sumar A + (~B) + 1 si se usa adder).
        """
        a15 = (a_u & MSB) != 0
        b15 = (b_u & MSB) != 0
        r15 = (r_u & MSB) != 0
        return (a15 and not b15 and not r15) or (not a15 and b15 and r15)

    def op_add(self, A, B):
        A_u = to_unsigned16(A)
        B_u = to_unsigned16(B)
        r = (A_u + B_u) & MASK16
        V = self._overflow_add(A_u, B_u, r)
        self.result = r
        self._set_flags_from_result(r, overflow=V, op_is_arith=True)
        return r

    def op_sub(self, A, B):
        A_u = to_unsigned16(A)
        B_u = to_unsigned16(B)
        # Compute A - B in 16-bit (equivalent to A + (~B) + 1)
        r = (A_u - B_u) & MASK16
        V = self._overflow_sub(A_u, B_u, r)
        self.result = r
        self._set_flags_from_result(r, overflow=V, op_is_arith=True)
        return r

    def op_and(self, A, B):
        r = to_unsigned16(A) & to_unsigned16(B)
        self.result = r
        self._set_flags_from_result(r, overflow=0, op_is_arith=False)
        return r

    def op_or(self, A, B):
        r = to_unsigned16(A) | to_unsigned16(B)
        self.result = r
        self._set_flags_from_result(r, overflow=0, op_is_arith=False)
        return r

    def op_pass_a(self, A, B=None):
        r = to_unsigned16(A)
        self.result = r
        self._set_flags_from_result(r, overflow=0, op_is_arith=False)
        return r

    def compute(self, alu_ctrl, A, B):
        """Ejecuta la operación indicada por alu_ctrl (int 0..7).
        Devuelve (result_u16, flags_dict).
        """
        code = alu_ctrl & 0b111
        if code == 0b000:
            self.op_add(A,B)
        elif code == 0b001:
            self.op_sub(A,B)
        elif code == 0b010:
            self.op_and(A,B)
        elif code == 0b011:
            self.op_or(A,B)
        elif code == 0b100:
            self.op_pass_a(A,B)
        else:
            # códigos 101..111 => 0
            self.result = 0
            self._set_flags_from_result(0, overflow=0, op_is_arith=False)
        return self.result, dict(self.flags)

# ---------------------------
# Pruebas / ejemplos
# ---------------------------
def print_state(alu, A, B, ctrl, label=""):
    res, flags = alu.compute(ctrl, A, B)
    print(f"{label} A=0x{A:04X} ({to_signed16(A)})  B=0x{B:04X} ({to_signed16(B)})  "
          f"ctrl={ctrl:03b} -> RESULT=0x{res:04X} ({to_signed16(res)}), Z={flags['Z']} N={flags['N']} V={flags['V']}")

def run_tests():
    alu = ALU16()
    print("Pruebas ALU 16-bit\n-------------------")
    # ADD 5 + 2 = 7
    print_state(alu, 5, 2, 0b000, label="ADD")
    # SUB 5 - 2 = 3
    print_state(alu, 5, 2, 0b001, label="SUB (5-2)")
    # SUB 5 - 9 -> negativo
    print_state(alu, 5, 9, 0b001, label="SUB (5-9)")
    # CMP equal (7-7)
    print_state(alu, 7, 7, 0b001, label="CMP equal (7-7)")
    # AND
    print_state(alu, 0x00FF, 0x0F0F, 0b010, label="AND")
    # OR
    print_state(alu, 0x00FF, 0x0F0F, 0b011, label="OR")
    # PASS A
    print_state(alu, 0x1234, 0, 0b100, label="PASS A (MOV)")
    # Overflow ADD: 0x7FFF + 1 -> overflow
    print_state(alu, 0x7FFF, 1, 0b000, label="ADD overflow test")
    # Overflow SUB: -32768 - 1 -> overflow (0x8000 - 1)
    print_state(alu, 0x8000, 1, 0b001, label="SUB overflow test")

    # Ejemplo de JLT (A < B) usando flags después de CMP (SUB):
    alu.compute(0b001, 5, 9)   # CMP 5 - 9
    flags = alu.flags
    jlt = (flags['N'] ^ flags['V']) == 1   # JLT condition for signed compare
    print(f"\nCMP 5-9 -> N={flags['N']} V={flags['V']}  => JLT={(jlt)} (N xor V)")

if __name__ == "__main__":
    run_tests()
