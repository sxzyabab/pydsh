'差异块的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='diff-block'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.差异块{{ {样式({
    '溢出':'hidden',
    '字体':变量('dsw-font-markdown-code-block'),
    '显示':'flex','弹性方向':'column',
})} }}

{前缀}.差异行{{ {样式({
    '盒模型':'border-box','最小高度':'1lh',
    '内边距':f'0 22{像素}','空白':'pre',
})} }}

{前缀}.差异删{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
    '背景':变量('dsw-alias-code-diff-deleted'),
    '盒阴影':f'inset 3{像素} 0 0 var(--dsw-alias-state-error-primary)',
})} }}

{前缀}.差异增{{ {样式({
    '颜色':变量('dsw-alias-state-success-primary'),
    '背景':变量('dsw-alias-code-diff-added'),
    '盒阴影':f'inset 3{像素} 0 0 var(--dsw-alias-state-success-primary)',
})} }}

{前缀}.差异径{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),'字重':500,
})} }}

{前缀}.差异隙{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'差异块样式',
}]
