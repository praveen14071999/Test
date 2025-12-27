#
#
# def tokenize(s):
#     token_pattern = re.compile(
#         r"(\$\$\w+|'[^']*'|>=|<=|<>|!=|==|[A-Za-z_]\w*|\d+\.\d+|\d+|[=<>+\-*/%(),.])"
#     )
#     return token_pattern.findall(s)
#
# def wrap_tokens(expr, columns):
#     tokens = tokenize(expr)
#     keywords = set([
#         'IIF','DECODE','CASE','WHEN','THEN','ELSE','END',
#         'ISNULL','ISNOTNULL','AND','OR','NOT','IN','LIKE','NULL'
#     ])
#     out = []
#     i = 0
#     while i < len(tokens):
#         tok = tokens[i]
#
#         # Handle equality
#         if tok == '=':
#             out.append('==')
#
#         # Parameters
#         elif tok.startswith('$$'):
#             out.append(f"lit({tok[2:]})")
#
#         # # String literal
#         # elif tok.startswith("'") and tok.endswith("'"):
#         #     out.append(f"lit({tok})")
#
#         # Numeric literal
#         elif re.fullmatch(r'\d+\.\d+|\d+', tok):
#             out.append(f"lit({tok})")
#
#         # Identifiers
#         elif re.fullmatch(r'[A-Za-z_]\w*', tok):
#             up = tok.upper()
#
#             # --- ✅ Add ISNULL / ISNOTNULL handling here ---
#             if up == "ISNULL" and i + 2 < len(tokens) and tokens[i+1] == "(":
#                 inner = tokens[i+2]
#                 if inner in columns:
#                     out.append(f"col('{inner}').isNull()")
#                 else:
#                     out.append(f"{inner}.isNull()")
#                 # Skip over "ISNULL ( inner )"
#                 i += 3
#                 while i < len(tokens) and tokens[i] != ')':
#                     i += 1
#                 # skip closing )
#                 i += 1
#                 continue
#
#             elif up == "ISNOTNULL" and i + 2 < len(tokens) and tokens[i+1] == "(":
#                 inner = tokens[i+2]
#                 if inner in columns:
#                     out.append(f"col('{inner}').isNotNull()")
#                 else:
#                     out.append(f"{inner}.isNotNull()")
#                 i += 3
#                 while i < len(tokens) and tokens[i] != ')':
#                     i += 1
#                 i += 1
#                 continue
#             # ------------------------------------------------
#
#             # Function names
#             if i + 1 < len(tokens) and tokens[i + 1] == '(':
#                 out.append(tok)
#             elif up in keywords:
#                 out.append(tok)
#             elif tok in columns:
#                 out.append(f"col('{tok}')")
#             else:
#                 out.append(tok)
#
#         else:
#             out.append(tok)
#
#         i += 1
#
#     # (rest of your formatting code unchanged)
#     res = ''
#     bin_ops = {'==','!=','<=','>=','<','>','+','-','*','/','%','='}
#     for t in out:
#         if t in bin_ops:
#             res += ' ' + t + ' '
#         elif t == ',':
#             res = res.rstrip() + ','
#             res += ' '
#         elif t == '(':
#             res += t
#         elif t == ')':
#             res += t
#         elif t == '.':
#             res += t
#         else:
#             if res == '' or res.endswith('(') or res.endswith(' '):
#                 res += t
#             else:
#                 res += ' ' + t
#     res = re.sub(r'\s+', ' ', res).strip()
#     return res
#
#
# def split_top_level_commas(s):
#     parts = []
#     cur = []
#     depth = 0
#     i = 0
#     while i < len(s):
#         ch = s[i]
#         if ch == '(':
#             depth += 1
#             cur.append(ch)
#         elif ch == ')':
#             depth -= 1
#             cur.append(ch)
#         elif ch == ',' and depth == 0:
#             parts.append(''.join(cur).strip())
#             cur = []
#         else:
#             cur.append(ch)
#         i += 1
#     parts.append(''.join(cur).strip())
#     return parts
#
# import re
#
# def handle_concat_pipes(expr, columns):
#     """Convert col1 || col2 || 'text' into concat(col1, col2, lit('text'))."""
#     parts = re.split(r'\|\|', expr)
#     wrapped_parts = [wrap_tokens(p.strip(), columns) for p in parts]
#     return f"concat({', '.join(wrapped_parts)})" if len(parts) > 1 else wrapped_parts[0]
#
# def inf_to_pyspark(expr, columns=None):
#     if columns is None:
#         columns = []
#     s = expr.strip()
#     up = s.upper()
#
#     # print(type(s))
#
#
#         # return s
#
#     if s in  ('SESSSTARTTIME',':UDF.NOW_AS_DATE_TIME_OFFSET_STRING()')  :
#         s = 'current_timestamp()'
#
#     if s in  (':UDF.MAX_DATE_TIME_OFFSET_STRING()')  :
#         s = '9999-12-31T23:59:59+00:00'
#
#     if s in 'NULL':
#         s = 'lit(None)'
#
#     # Handle IIF
#     if up.startswith('IIF'):
#         inner = s[s.find('(')+1:s.rfind(')')]
#         parts = split_top_level_commas(inner)
#         cond, tval, fval = parts
#         cond = re.sub(r'(?<![!<>=])=(?!=)', '==', cond)
#         wrapped_cond = wrap_tokens(cond, columns)
#         wrapped_t = inf_to_pyspark(tval.strip(), columns)
#         wrapped_f = inf_to_pyspark(fval.strip(), columns)
#         s = f"when({wrapped_cond}, {wrapped_t}).otherwise({wrapped_f})"
#         # return s
#
#     # Handle DECODE
#     if up.startswith('DECODE'):
#         inner = s[s.find('(')+1:s.rfind(')')]
#         parts = split_top_level_commas(inner)
#         expr_col = wrap_tokens(parts[0], columns)
#         out = ""
#         for i in range(1, len(parts)-1, 2):
#             val = wrap_tokens(parts[i], columns)
#             res = wrap_tokens(parts[i+1], columns)
#             out += f"when({expr_col} == {val}, {res})."
#         default_val = wrap_tokens(parts[-1], columns)
#         s = out + f"otherwise({default_val})"
#
#     # Handle CONCAT function
#     if up.startswith('CONCAT'):
#         inner = s[s.find('(')+1:s.rfind(')')]
#         args = split_top_level_commas(inner)
#         wrapped_args = [wrap_tokens(arg.strip(), columns) for arg in args]
#         s = f"concat({', '.join(wrapped_args)})"
#
#     # Handle || operator
#     if "||" in s:
#         s = handle_concat_pipes(s, columns)
#
#
#     # General path
#     s2 = re.sub(r'(?<![!<>=])=(?!=)', '==', s)
#     s = wrap_tokens(s2, columns)
#     s = re.sub(r'ISNULL\s*\(\s*(col\([^)]+\))\s*\)', r"\1.isNull()", s, flags=re.IGNORECASE)
#     s = re.sub(r'ISNOTNULL\s*\(\s*(col\([^)]+\))\s*\)', r"\1.isNotNull()", s, flags=re.IGNORECASE)
#
#     patterns = [
#         re.compile(
#             r"TO_CHAR\s*\(\s*TO_DATE\s*\(\s*SUBSTR\((\w+),\s*1,\s*10\)\s*,\s*'YYYY-MM-DD'\s*\)\s*,\s*'YYYYMMDD'\s*\)",
#             re.IGNORECASE
#         ),
#         re.compile(r"SOME_OTHER_PATTERN", re.IGNORECASE)
#     ]
#
#     # ✅ Equivalent of "in"
#     if any(p.search(s) for p in patterns):
#         s = patterns[0].sub(
#             r'date_format(to_date(substring("\1", 1, 10), "yyyy-MM-dd"), "yyyyMMdd")',
#             s
#         )
#
#     return s

#----------------------------------------------------------------------------------------------------------------------

import re
from pyspark.sql.functions import col, lit, concat, when, upper, to_date, date_format, current_timestamp


# ---------------- Atomic value conversion ----------------
def convert_value(val: str, col_list: list):
    val = val.strip()
    if not val or val.upper() == "NULL":
        return "lit(None)"
    if val.startswith("'") and val.endswith("'"):
        return f"lit({val})"
    if val.isdigit():
        return f"lit({val})"
    if val in col_list:
        return f"col('{val}')"
    if val.startswith("$$"):
        return f"lit({val[2:]})"
    return f"lit('{val}')"


# ---------------- DECODE builder ----------------
def build_decode(inner: str, col_list: list):
    parts = re.findall(r"'[^']*'|[^,]+", inner)
    parts = [p.strip() for p in parts]
    column = parts[0]
    conds = parts[1:]
    expr = None
    for i in range(0, len(conds) - 1, 2):
        value = convert_value(conds[i], col_list)
        result = convert_value(conds[i + 1], col_list)
        expr = f"when(col('{column}') == {value}, {result})" if expr is None else f"{expr}.when(col('{column}') == {value}, {result})"
    if len(conds) % 2 == 1:
        expr = f"{expr}.otherwise({convert_value(conds[-1], col_list)})"
    else:
        expr = f"{expr}.otherwise(lit(None))"
    return expr


# ---------------- CONCAT builder ----------------
def build_concat(inner: str, col_list: list):
    parts = re.findall(r"'[^']*'|[^,]+", inner)
    parts = [p.strip() for p in parts]
    converted = [convert_value(p, col_list) for p in parts]
    return f"concat({', '.join(converted)})"


# ---------------- || concatenation ----------------
def build_concat_doublepipe(expr_str: str, col_list: list):
    parts = [p.strip() for p in expr_str.split("||")]
    converted = [resolve_expression(p, col_list) for p in parts]
    return f"concat({', '.join(converted)})"


# ---------------- Split IIF into 3 parts (recursive) ----------------
def split_iif_parts(inner: str):
    """Split IIF(inner) into [condition, true_val, false_val] respecting nested parentheses"""
    depth = 0
    parts = []
    current = ""
    for char in inner:
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
        if char == "," and depth == 0:
            parts.append(current.strip())
            current = ""
        else:
            current += char
    parts.append(current.strip())
    if len(parts) != 3:
        raise ValueError(f"Invalid IIF syntax: {inner}")
    return parts

# ---------------- Build IIF expression recursively ----------------
def build_iif(inner: str, col_list: list):
    condition, true_val, false_val = split_iif_parts(inner)
    # recursively resolve each part
    cond_expr = resolve_expression(condition, col_list)
    true_expr = resolve_expression(true_val, col_list)
    false_expr = resolve_expression(false_val, col_list)
    return f"when({cond_expr}, {true_expr}).otherwise({false_expr})"



def build_decode_true(inner: str, col_list: list):
    """
    Handles DECODE(TRUE, cond1, val1, cond2, val2, ..., default)
    Converts to PySpark when/otherwise chain.
    """

    # Step 1: remove comments (-- ...) and the leading TRUE
    inner = re.sub(r"--.*", "", inner)          # remove comments
    inner = inner.strip()
    if inner.upper().startswith("TRUE,"):
        inner = inner[5:].strip()

    # Step 2: split by commas but preserve quoted text
    parts = re.findall(r"'[^']*'|[^,]+", inner)
    parts = [p.strip() for p in parts if p.strip()]

    # Step 3: create (condition, value) pairs
    cond_val_pairs = [(parts[i], parts[i+1]) for i in range(0, len(parts)-1, 2)]
    default_val = parts[-1] if len(parts) % 2 == 1 else None

    def convert_condition(cond):
        cond = cond.strip()
        if cond.startswith("(") and cond.endswith(")"):
            cond = cond[1:-1].strip()

        # OR has lower precedence
        if re.search(r"\bOR\b", cond, re.IGNORECASE):
            parts = re.split(r"\bOR\b", cond, flags=re.IGNORECASE)
            converted = [convert_condition(p) for p in parts]
            converted = [c for c in converted if c is not None]
            if not converted:
                return None
            return " | ".join(converted)

        # AND has higher precedence
        if re.search(r"\bAND\b", cond, re.IGNORECASE):
            parts = re.split(r"\bAND\b", cond, flags=re.IGNORECASE)
            converted = [convert_condition(p) for p in parts]
            converted = [c for c in converted if c is not None]
            if not converted:
                return None
            return " & ".join(converted)

        # Single condition
        for pattern, func in expr_map.items():
            m = re.fullmatch(pattern, cond, re.IGNORECASE)
            if m:
                val = func(m, col_list)
                if val is not None:
                    return val

        # fallback to column/literal
        try:
            return convert_value(cond, col_list)
        except ValueError:
            # if convert_value fails, return a dummy literal to prevent None
            return f"lit('{cond}')"

    # Step 4: build PySpark when/otherwise chain
    expr = ""
    for cond, val in cond_val_pairs:
        cond_expr = convert_condition(cond)
        val_expr = resolve_expression(val, col_list)
        expr += f".when({cond_expr}, {val_expr})"

    # Step 5: handle default value
    if default_val:
        expr += f".otherwise({resolve_expression(default_val, col_list)})"
    else:
        expr += ".otherwise(lit(None))"

    # Step 6: remove leading dot
    if expr.startswith(".when"):
        expr = expr[1:]

    return expr

# ---------------- Build UPPER expression (handles nested or complex inner) ----------------
# ---------------- Analyze UPPER wrapping ----------------
def build_upper_wrapped(expr: str, col_list: list):
    """
    Handles expressions like:
    UPPER(CONCAT(...) || ... )
    1. Detects if UPPER wraps entire expression
    2. Resolves inner expression using resolve_expression
    3. Applies upper() to final result
    """
    expr = expr.strip()
    if expr.upper().startswith("UPPER(") and expr.endswith(")"):
        # Extract inner content
        inner = expr[6:-1].strip()  # remove 'UPPER(' and final ')'
        # Resolve inner expression recursively
        inner_expr = resolve_expression(inner, col_list)
        # Apply upper to entire resolved expression
        return f"upper({inner_expr})"
    else:
        # If not wrapped, fallback to normal resolver
        return resolve_expression(expr, col_list)


#for AND ,OR operator filter condition
"""split the content based on operator and to check expr_maps"""
#------------------- start --------------

# Split expression based on AND / OR / | / or
def split_condition(expr):
    """
    Split expression based on AND / OR / | / or operators, preserving operators as separate tokens.
    Treat '|' and 'or' (case-insensitive) as OR.
    """
    expr = expr.strip()
    print(expr)
    # Split on AND, OR (any case), 'or', or | but keep them in the result
    tokens = re.split(r"(\s+AND\s+|\s+OR\s+|\s+or\s)", expr, flags=re.IGNORECASE)
    # Strip extra spaces and remove empty strings
    return [t.strip() for t in tokens if t.strip()]

# Convert a single condition using expr_map
def convert_condition(part, col_list):
    for pattern, func in expr_map.items():
        match = re.fullmatch(pattern, part, re.IGNORECASE)
        # print(match)
        if match:
            return func(match, col_list)
    # fallback to literal/column
    return convert_value(part, col_list)

#------------------- end --------------

# two upper functions is there so i want to mention if else function

def handle_upper(match, col_list):
    inner = match.group(1).strip()
    # Check if it matches pattern: UPPER(col) = 'VALUE'
    m_eq = re.fullmatch(r"UPPER\((\w+)\)\s*=\s*'([^']+)'", inner)
    if m_eq:
        col_name, value = m_eq.group(1), m_eq.group(2)
        return f"upper(col('{col_name}')) == lit('{value}')"
    else:
        # Otherwise just upper(col)
        return f"upper({resolve_expression(inner, col_list)})"






# ---------------- Pattern map ----------------
expr_map = {
    r"NULL": lambda m, cols: "lit(None)",
    r"UPPER\((\w+)\)": lambda m, cols: f"upper(col('{m.group(1)}'))",
    r"TO_DATE\((\w+),'YYYY-MM-DD'\)": lambda m, cols: f"to_date(col('{m.group(1)}'),'yyyy-MM-dd')",
    r"IIF\((\w+)\s+IS\s+NULL\s*,\s*([^,]+)\s*,\s*([^)]+)\)": lambda m,
                                                                    cols: f"when(col('{m.group(1)}').isNull(), {convert_value(m.group(2), cols)}).otherwise({convert_value(m.group(3), cols)})",
    r"DECODE\((.+)\)": lambda m, cols: build_decode(m.group(1), cols),
    r":UDF\.NOW_AS_DATE_TIME_OFFSET_STRING\(\)": lambda m, cols: "current_timestamp()",
    r":UDF\.MAX_DATE_TIME_OFFSET_STRING\(\)": lambda m, cols: "lit('9999-12-31T23:59:59+00:00')",
    r"SESSSTARTTIME": lambda m, cols: "current_timestamp()",
    r"CONCAT\((.+)\)": lambda m, cols: build_concat(m.group(1), cols),
    r"ISNOTNULL\((\w+)\)": lambda m, cols: f"col('{m.group(1)}').isNotNull()",
    r"TO_CHAR\(TO_DATE\(SUBSTR\((\w+),\s*(\d+),\s*(\d+)\),\s*'YYYY-MM-DD'\),\s*'YYYYMMDD'\)":
        lambda m, cols: f"date_format(to_date(col('{m.group(1)}').substr({m.group(2)}, {m.group(3)}), 'yyyy-MM-dd'), 'yyyyMMdd')",
        r"IIF\((.+)\)": lambda m, cols: build_iif(m.group(1), cols),
r"UPPER\((\w+)\)\s*=\s*'([^']+)'": lambda m, cols: f"upper(col('{m.group(1)}')) == lit('{m.group(2)}')",
r"ISNULL\((\w+)\)": lambda m, cols: f"col('{m.group(1)}').isNull()",
r"(\w+)\s*\+\s*(\d+)": lambda m, cols: f"col('{m.group(1)}') + {m.group(2)}",  #JobVersion+1
r"(\w+)\s*=\s*'([^']*)'": lambda m, cols: f"col('{m.group(1)}') == lit('{m.group(2)}')", # change_flag='D'
# ✅ NEW RULE for column-to-column comparison
#     r"(\w+)\s*=\s*(\w+)": lambda m, cols: f"col('{m.group(1)}') == col('{m.group(2)}')",
 #columname_1 == column_name_2
r"(\w+)\s*!=\s*'([^']*)'": lambda m, cols: f"col('{m.group(1)}') != lit('{m.group(2)}')", #columnname !='value'

r"'([^']*)'\s*(--.*)?$": lambda m, cols: f"lit('{m.group(1)}')", # "hardcodevalue --comment_line" (Hardcode value with comment line)

# r"UPPER\((.+)\)": lambda m, cols: build_upper_wrapped(m.group(1), cols),
    r"UPPER\((.+)\)": handle_upper,


    r"TO_CHAR\(TO_DATE\(SUBSTR\((\w+),\s*(\d+),\s*(\d+)\),\s*'YYYY-MM-DD'\),\s*'YYYYMMDD'\)?":
    lambda m, cols: f"date_format(to_date(col('{m.group(1)}').substr({m.group(2)}, {m.group(3)}), 'yyyy-MM-dd'), 'yyyyMMdd')",
# IIF with column comparison: IIF(change_flag='D',1,0)
r"IIF\s*\(\s*(\w+)\s*=\s*'([^']+)'\s*,\s*(\d+)\s*,\s*(\d+)\s*\)":
    lambda m, cols: f"when(col('{m.group(1)}') == lit('{m.group(2)}'), lit({m.group(3)})).otherwise(lit({m.group(4)}))",

# NOT ISNULL(col) → means → col.isNotNull().
r"NOT\s+ISNULL\((\w+)\)": lambda m, cols: f"col('{m.group(1)}').isNotNull()",

#Input : IN (change_flag,'AMEND','N','C')
r"IN\s*\(\s*(\w+)\s*,\s*'([^']+(?:'\s*,\s*'[^']+)*)'\s*\)":
    lambda m, cols: f"col('{m.group(1)}').isin({', '.join([repr(v.strip()) for v in re.findall(r'\'([^\']*)\'', m.group(0))][1:])})",

# StgId <>0
r"(\w+)\s*<>\s*(\d+)": lambda m, cols: f"col('{m.group(1)}') != lit({m.group(2)})",

# JobVersion > 0
r"(\w+)\s*>\s*(\d+)": lambda m, cols: f"col('{m.group(1)}') > lit({m.group(2)})",

    # Match pattern like "NewLookupRow=1" or with spaces
    r"^\s*NewLookupRow\s*=\s*1\s*$": lambda m, cols: 'col("NewLookupRow") == lit(1)',


}


# ---------------- Main resolver ----------------
def resolve_expression(expr: str, col_list: list):
    expr = expr.strip()

    # 1️⃣ Handle || concatenation first
    if "||" in expr:
        return build_concat_doublepipe(expr, col_list)

    # 2️⃣ Detect DECODE(TRUE, …)
    if expr.upper().startswith("DECODE(TRUE"):
        inner = expr[7:-1]  # remove DECODE( and closing )
        return build_decode_true(inner, col_list)

    # 2️⃣ Check for DECODE or CONCAT explicitly
    if expr.upper().startswith("DECODE("):
        inner = expr[7:-1]  # remove DECODE( and closing )
        return build_decode(inner, col_list)
    if expr.upper().startswith("CONCAT("):
        inner = expr[7:-1]  # remove CONCAT( and closing )
        return build_concat(inner, col_list)

    # 3️⃣ Match patterns in expr_map
    # for pattern, func in expr_map.items():
    #     match = re.fullmatch(pattern, expr, re.IGNORECASE)
    #     if match:
    #         return func(match, col_list)

        # 1️⃣ Handle UPPER wrapping entire expression first
    if expr.upper().startswith("UPPER(") and expr.endswith(")"):
        return build_upper_wrapped(expr, col_list)

        # 4️⃣ Handle AND/OR expressions
    if any(op in expr.upper() for op in ["AND", "OR"]) or "or" in expr or "|" in expr:
        tokens = split_condition(expr)
        result_parts = []
        for t in tokens:
            t_upper = t.upper()
            if t_upper == "AND":
                result_parts.append("&")
            elif t_upper in ["OR", "or"]:
                result_parts.append("|")
            else:
                # Wrap each condition in parentheses after converting
                result_parts.append(f"({convert_condition(t, col_list)})")
        return " ".join(result_parts)

    for pattern, func in expr_map.items():
        match = re.fullmatch(pattern, expr, re.IGNORECASE)
        if match:
            return func(match, col_list)
    # return expr


    # # Iterate patterns using search
    # for pattern, func in expr_map.items():
    #     m = re.search(pattern, expr, re.IGNORECASE)
    #     if m:
    #         return func(m, col_list)

    # 4️⃣ Fallback: treat as column/literal
    return convert_value(expr, col_list)


# ---------------- Example usage ----------------
col_list = ['Date', 'FamilyCode', 'Portfolio', 'Benchmark', 'Job', 'JobOrder', 'FileId', 'FileName','new_EntityId']

# Example 1: TO_CHAR(TO_DATE(SUBSTR(...)))
expr1 = """SESSSTARTTIME"""
print(resolve_expression(expr1, col_list))
#
# # Example 2: || concatenation
# expr2 = "UPPER(TO_CHAR(TO_DATE(SUBSTR(Date, 1, 10), 'YYYY-MM-DD'), 'YYYYMMDD')||'|'||Job||'|'||FamilyCode||'|'||Portfolio||'|'||Benchmark)"
# print(resolve_expression(expr2, col_list))
#
# # # Example 3: DECODE function
# expr3 = "TO_CHAR(TO_DATE(SUBSTR(Date, 1, 10), 'YYYY-MM-DD'), 'YYYYMMDD')"
# print(resolve_expression(expr3, col_list))
# #
# # # Example 4: CONCAT function
# expr4 = "UPPER(TO_CHAR(TO_DATE(SUBSTR(Date, 1, 10), 'YYYY-MM-DD'), 'YYYYMMDD')||'|'||Job||'|'||FamilyCode||'|'||Portfolio||'|'||Benchmark)"
# print(resolve_expression(expr4, col_list))



