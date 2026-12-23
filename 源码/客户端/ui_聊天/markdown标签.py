from __future__ import annotations

__all__=['标签表']


class 标签表:
    '共享 Markdown 的中文标签。代码块与脚注两张'
    @staticmethod
    def markdown标签(翻译:object=None)->dict:
        '代码块和脚注交给共享 Markdown。字是公共中文表里实际取到的原文'
        return {
            'code':{
                'copyLabel':'复制',
                'copiedLabel':'复制成功',
                'toolbarLabels':{
                    'codeLabel':'代码块',
                    'wrapLabel':'自动换行',
                    'unwrapLabel':'取消自动换行',
                },
            },
            'footnotes':'脚注',
        }
