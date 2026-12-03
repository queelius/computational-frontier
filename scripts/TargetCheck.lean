/-
Check a compiled problem statement's `lean_targets` metadata.

Usage: lean --run scripts/TargetCheck.lean <olean dir> <module> <targets JSON>

`<targets JSON>` is the `lean_targets` list from problem.json. The statement must already
be compiled (`lean -o <olean dir>/<module>.olean`). This script imports that `.olean` as
data: nothing in the statement is elaborated or run here, so commands in it (`#exit`,
macros, `#eval`) cannot affect the checks. The toolchain's library comes first in the
search path, so the statement cannot shadow a core module.

Prints a JSON array of error strings. Exit code 0 if it is empty, 1 otherwise.
-/
import Lean

open Lean

structure Target where
  decl : String
  holes : Array String
  deriving FromJson

/-- Errors for one target: it must be a theorem whose type uses each of its answer holes,
and each hole must be a definition of type `Nat`. -/
def targetErrors (env : Environment) (t : Target) : Array String := Id.run do
  let decl := t.decl.toName
  let holes := t.holes.map String.toName
  let mut errs := #[]
  match env.find? decl with
  | some (.thmInfo tv) =>
    let used := tv.type.getUsedConstants
    for h in holes do
      unless used.contains h do
        errs := errs.push s!"target {decl} does not mention its answer hole {h}"
  | some _ => errs := errs.push s!"target {decl} is not a theorem"
  | none => errs := errs.push s!"target {decl} is not declared in the statement"
  for h in holes do
    let isNatDef := match env.find? h with
      | some (.defnInfo dv) => dv.type == mkConst ``Nat
      | _ => false
    unless isNatDef do
      errs := errs.push s!"answer hole {h} must be a definition of type Nat"
  return errs

def main (args : List String) : IO UInt32 := do
  let [oleanDir, modName, targetsJson] := args
    | IO.eprintln "usage: lean --run TargetCheck.lean <olean dir> <module> <targets JSON>"
      return 2
  let targets ← match Json.parse targetsJson >>= fromJson? (α := Array Target) with
    | .ok ts => pure ts
    | .error e => IO.eprintln s!"bad targets JSON: {e}"; return 2
  let some sysroot := (← IO.appDir).parent
    | IO.eprintln "cannot locate the Lean toolchain"; return 2
  searchPathRef.set [sysroot / "lib" / "lean", oleanDir]
  let env ← importModules #[{ module := modName.toName }] {}
  let errs := targets.foldl (fun acc t => acc ++ targetErrors env t) #[]
  IO.println (toJson errs).compress
  return if errs.isEmpty then 0 else 1
