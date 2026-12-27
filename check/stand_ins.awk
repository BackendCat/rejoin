# Reads upstream's file and then its stand-in. Fails unless each name that the stand-in imports and each of its whole
# declarations is upstream's too, and unless there was a declaration to compare.
# A declaration runs to the next line of its own depth that follows a blank one, so it counts as different if it lacks
# a clause or a field. It is compared together with the `mod` line that it stands under.
function close_statement(    parts, names, i) {
  if (statement ~ /^(pub )?(from|use) /) {
    sub(/^pub /, "", statement)
    if (split(statement, parts, " use ") == 2) {
      split(parts[2], names, /, */)
      for (i in names) if (names[i] != "") check("import", parts[1] " use " names[i])
    } else check("import", statement)
  } else if (statement != "") check("declaration", module "\n" statement)
  statement = ""
}

function check(kind, text) {
  if (reads_upstream) { upstream[kind, text]; return }
  if (kind == "declaration") compared++
  if ((kind, text) in upstream) return
  sub(/^[^\n]*\n */, "", text)
  sub(/\n.*/, "", text)
  print "differs from upstream: " text > "/dev/stderr"
  differs = 1
}

function finish_file() {
  close_statement()
  if (in_header) {
    print "unfinished module header: " module > "/dev/stderr"
    differs = 1
  }
}

FNR == 1 { finish_file(); reads_upstream = NR == 1; module = ""; in_header = 0; after_blank = 1 }
/^ *$/ { after_blank = 1; next }
/^ *--( |$)/ { next }

/^mod / { finish_file(); module = ""; in_header = 1 }
in_header { sub(/[[:space:]]+$/, ""); module = module $0; in_header = !/ where$/; after_blank = 1; next }

/^[^ ]/ && (after_blank || /^(pub )?(from|use) / || statement ~ /^(pub )?(from|use) /) {
  close_statement()
  module = ""
}
/^  [^ ]/ && module != "" && after_blank { close_statement() }
{
  if (statement ~ /^(pub )?(from|use) /) { sub(/^ */, ""); statement = statement " " $0 }
  else statement = statement (statement == "" ? "" : "\n") $0
  after_blank = 0
}

END {
  finish_file()
  if (!compared) print "nothing to compare in " FILENAME > "/dev/stderr"
  if (differs || !compared) exit 1
  print compared
}
