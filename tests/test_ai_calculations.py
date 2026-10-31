"""Execute published small calculations inside the existing portable limits."""
from pathlib import Path
import ast
import re
import unittest
from backend.config import CONTENT_DIR
from backend.portable_runner import run


class AICalculationTests(unittest.TestCase):
    def test_published_python_calculations_match_their_stated_outputs(self):
        cases=[('ai-python-environment','values = [2, 4, 6]','12\n4.0'),('ai-math-optimisation','gradient =','16\n-16\n2.6'),('ai-probability-evaluation','tp = 18','0.75\n0.9\n0.92'),('ai-neural-cnn','grad_w =','2.0\n-4.0\n0.9 0.2'),('ai-transformers-generative','weights =','5.0'),('ai-rag-finetuning','relevant =','0.5\n0.5'),('ai-evaluation-operations','input_tokens =','0.018\n1.8')]
        for lesson,marker,expected in cases:
            with self.subTest(lesson=lesson):
                body=(CONTENT_DIR/'lessons/ai-masterclass'/f'{lesson}.md').read_text(encoding='utf-8')
                blocks=re.findall(r'```[^\n]*\n(.*?)```',body,re.S)
                code=next(b for b in blocks if marker in b)
                self.assertEqual(run(code),(True,expected))

    def test_fixed_convolution_arrays_reconcile_without_installing_a_framework(self):
        body=(CONTENT_DIR/'lessons/ai-masterclass/ai-neural-cnn.md').read_text(encoding='utf-8')
        code=next(b for b in re.findall(r'```[^\n]*\n(.*?)```',body,re.S) if 'import torch' in b)
        arrays=[ast.literal_eval(n.args[0]) for n in ast.walk(ast.parse(code)) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and isinstance(n.func.value,ast.Name) and n.func.value.id=='torch' and n.func.attr=='tensor']
        image=next(a[0][0] for a in arrays if len(a[0][0])==3)
        kernel=next(a[0][0] for a in arrays if len(a[0][0])==2)
        result=[[sum(image[r+i][c+j]*kernel[i][j] for i in range(2) for j in range(2)) for c in range(2)] for r in range(2)]
        self.assertEqual(result,[[-4.0,-4.0],[-4.0,-4.0]])
