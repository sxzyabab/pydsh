'Json树的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='json-tree'
前缀=f'[data-dsh-css="{样式模块}"]'

#着色一律取 json-tree 令牌；深浅两套在 设计平台 的 body 规则里各写一份，这里不再写第二份暗色覆盖
样式文本=f'''
{前缀}.Json树{{ {样式({
    变量('json-tree-property'):'var(--dsw-alias-json-tree-property)',
    变量('json-tree-string'):'var(--dsw-alias-json-tree-string)',
    变量('json-tree-number'):'var(--dsw-alias-json-tree-number)',
    变量('json-tree-keyword'):'var(--dsw-alias-json-tree-keyword)',
    变量('json-tree-punctuation'):'var(--dsw-alias-json-tree-punctuation)',
    变量('json-tree-hover'):'var(--dsw-alias-json-tree-hover)',
    '最小宽度':0,'溢出':'auto','定位':'relative',
    '颜色':变量('dsw-alias-label-primary'),
    '背景':变量('dsw-alias-bg-layer-1'),
    '字体':f'12{像素}/16{像素} var(--ds-font-family-code)',
    '水平过度滚动':'contain',
    '垂直过度滚动':'auto',
    '显示':'flex','弹性方向':'column',
})} }}

{前缀}.Json树行{{ {样式({
    '定位':'relative','盒模型':'border-box',
    '最小宽度':0,'最小高度':f'16{像素}',
    '内边距':f'0 0 0 10{像素}',
    '空白':'pre-wrap','溢出换行':'anywhere',
    '显示':'flex','弹性方向':'column',
})} }}

/* 悬停只给本行上色，不进到子行：子行各自会再命中一次自己的规则 */
@media (hover: hover){{
    {前缀}.Json树行:hover > {前缀}.本行{{ {样式({'背景':变量('json-tree-hover')})} }}
}}

{前缀}.Json树行 > {前缀}.本行{{ {样式({
    '显示':'flex','弹性方向':'row','间距':f'4{像素}',
})} }}

/* 展开钮：一个小三角，展开时转 90 度。文字留给读屏，屏幕上不占位 */
{前缀}.展开钮{{ {样式({
    '弹性':'none','宽度':f'8{像素}','内边距':0,'边框':0,
    '背景':'transparent','颜色':变量('json-tree-punctuation'),
    '字号':0,'行高':0,'光标':'pointer',
    '溢出':'hidden','文本对齐':'left',
})} }}

{前缀}.字段名{{ {样式({
    '弹性':'none','右外边距':f'3{像素}',
    '颜色':变量('json-tree-property'),
})} }}

/* 各值按种类上色。令牌只给了这五档，其余走次级标签色 */
{前缀}.值-string{{ {样式({'颜色':变量('json-tree-string')})} }}
{前缀}.值-number{{ {样式({'颜色':变量('json-tree-number')})} }}
{前缀}.值-keyword{{ {样式({'颜色':变量('json-tree-keyword')})} }}
{前缀}.值-other{{ {样式({'颜色':变量('dsw-alias-label-secondary')})} }}
{前缀}.值-preview,{前缀}.标点{{ {样式({
    '颜色':变量('json-tree-punctuation'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'Json树样式',
}]
