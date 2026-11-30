set_option warningAsError true

/-- Ejercicio didáctico: una iteración de paso unitario preserva esta fórmula exacta. -/
theorem pasoExacto (x h : Nat) : x + (h + 1) = (x + h) + 1 :=
  (Nat.add_assoc x h 1).symm

#print axioms pasoExacto
