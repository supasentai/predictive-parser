import re
import sys

class RecursiveDescentParser:
    def __init__(self, expression):
        self.input_string = expression
        self.tokens = []
        self.current_token_idx = 0
        self.lookahead = None

    # --- MODULE XỬ LÝ LỖI ---
    def handle_error(self, message):
        """Dừng chương trình và báo lỗi chi tiết"""
        token_value = self.lookahead[1] if self.lookahead else "None"
        error_msg = f"\n[!] LỖI CÚ PHÁP: {message}\n    --> Tại ký hiệu: '{token_value}'"
        raise SyntaxError(error_msg)

    # --- 1. TOKENIZER (Đã nâng cấp để hiểu số) ---
    def tokenizer(self, expression):
        token_specification = [
            ('NUMBER',  r'\d+(\.\d+)?'), # Hỗ trợ số
            ('PLUS',    r'\+'),
            ('MINUS',   r'-'),
            ('MUL',     r'\*'),
            ('DIV',     r'/'),
            ('LPAREN',  r'\('),
            ('RPAREN',  r'\)'),
            ('ID',      r'[a-zA-Z_]\w*'), # Giữ ID để test các case cũ
            ('SKIP',    r'[ \t]+'),
            ('MISMATCH', r'.'),
        ]
        tok_regex = '|'.join('(?P<%s>%s)' % pair for pair in token_specification)
        tokens = []
        for mo in re.finditer(tok_regex, expression):
            kind = mo.lastgroup
            value = mo.group()
            if kind == 'SKIP':
                continue
            elif kind == 'MISMATCH':
                self.lookahead = ('MISMATCH', value)
                self.handle_error(f"Ký tự '{value}' không hợp lệ.")
            else:
                tokens.append((kind, value))
        tokens.append(('EOF', 'EOF'))
        return tokens

    def update_lookahead(self):
        if self.current_token_idx < len(self.tokens):
            self.lookahead = self.tokens[self.current_token_idx]

    def match(self, expected_kind):
        if self.lookahead[0] == expected_kind:
            # IN LOG: Giữ lại dòng này theo yêu cầu của bạn
            print(f"   [Match] {self.lookahead[1]}") 
            self.current_token_idx += 1
            self.update_lookahead()
        else:
            self.handle_error(f"Mong đợi '{expected_kind}'")

    # --- 2. PARSER & EVALUATOR (Có tính toán + Log hiển thị) ---
    
    def parseE(self):
        """E -> T E'"""
        print("-> Vào parseE") # LOG
        val_T = self.parseT()
        return self.parseEPrime(val_T)

    def parseEPrime(self, inherited_value):
        """E' -> + T E' | - T E' | ε"""
        token_type = self.lookahead[0]

        if token_type == 'PLUS':
            self.match('PLUS')
            val_T = self.parseT()
            current_val = inherited_value + val_T
            return self.parseEPrime(current_val)

        elif token_type == 'MINUS':
            self.match('MINUS')
            val_T = self.parseT()
            current_val = inherited_value - val_T
            return self.parseEPrime(current_val)

        # CHECK FOLLOW(E')
        elif token_type in ('RPAREN', 'EOF'):
            return inherited_value
        
        else:
            self.handle_error("Lỗi trong E'. Mong đợi +, - hoặc )")

    def parseT(self):
        """T -> F T'"""
        print("  -> Vào parseT") # LOG
        val_F = self.parseF()
        return self.parseTPrime(val_F)

    def parseTPrime(self, inherited_value):
        """T' -> * F T' | / F T' | ε"""
        token_type = self.lookahead[0]

        if token_type == 'MUL':
            self.match('MUL')
            val_F = self.parseF()
            current_val = inherited_value * val_F
            return self.parseTPrime(current_val)

        elif token_type == 'DIV':
            self.match('DIV')
            val_F = self.parseF()
            if val_F == 0: self.handle_error("Lỗi chia cho 0")
            current_val = inherited_value / val_F
            return self.parseTPrime(current_val)

        # CHECK FOLLOW(T')
        elif token_type in ('PLUS', 'MINUS', 'RPAREN', 'EOF'):
            return inherited_value
            
        else:
            self.handle_error("Lỗi trong T'. Mong đợi *, / hoặc toán tử khác")

    def parseF(self):
        """F -> ( E ) | number | id"""
        print("    -> Vào parseF") # LOG
        token_type = self.lookahead[0]

        if token_type == 'NUMBER':
            val = float(self.lookahead[1])
            self.match('NUMBER')
            return val
            
        elif token_type == 'LPAREN':
            self.match('LPAREN')
            val = self.parseE()
            self.match('RPAREN')
            return val

        # Giữ lại ID chỉ để hiển thị (không tính toán được giá trị cụ thể -> gán bằng 0 hoặc 1)
        elif token_type == 'ID':
            self.match('ID')
            return 1.0 # Giá trị giả định cho biến id để code không crash
            
        else:
            self.handle_error("Toán hạng không hợp lệ. Mong đợi số hoặc '('")

    # --- ENTRY POINT ---
    def parse(self):
        try:
            print(f"\n" + "="*50)
            print(f"KIỂM TRA BIỂU THỨC: {self.input_string}")
            
            self.tokens = self.tokenizer(self.input_string)
            self.current_token_idx = 0
            self.update_lookahead()
            
            result = self.parseE()
            
            if self.lookahead[0] == 'EOF':
                print(">>> KẾT QUẢ: Chấp nhận biểu thức (Accepted)")
                # In thêm kết quả tính toán
                final_res = int(result) if result.is_integer() else round(result, 4)
                print(f">>> GIÁ TRỊ TÍNH TOÁN: {final_res}")
            else:
                self.handle_error("Dư thừa ký tự cuối cùng")
                
        except SyntaxError as e:
            print(f"{e}")
            print(">>> KẾT QUẢ: Phân tích thất bại")

# --- KIỂM THỬ ---
if __name__ == "__main__":
    test_cases = [
        "10 + 20 * 3",           # Case tính toán số
        "( id + id ) * id / id", # Case cũ của bạn (vẫn chạy được và in log)
        "2 * (5 + 3) - 4",       # Case hỗn hợp
        "10 + * 5"               # Case lỗi
    ]

    for expr in test_cases:
        parser = RecursiveDescentParser(expr)
        parser.parse()