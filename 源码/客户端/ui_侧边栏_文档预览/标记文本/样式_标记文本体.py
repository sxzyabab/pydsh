'标记文本体的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='markdown-body'
前缀=f'[data-dsh-css="{样式模块}"]'

#module.css 缺 frontmatter；组件原内联与上游一致，补进本模块
样式文本=f'''
/* The owner supplies scrolling; Markdown uses prose whitespace inside its source-oriented container. */
{前缀}.document{{ {样式({
    '最小宽度':0,'内边距':f'10{像素} 12{像素}',
    '字体族':'var(--dsw-font, inherit)','空白':'normal',
})} }}

/* Leading YAML frontmatter: a bordered metadata box above the body, never heading text. */
{前缀}.frontmatter{{ {样式({
    '外边距':f'0 0 16{像素}','内边距':f'10{像素} 12{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':变量('dsw-radius-md'),
    '背景':变量('dsw-alias-bg-layer-1'),
    '字体':变量('dsw-font-markdown-small'),
    '颜色':变量('dsw-alias-label-primary'),
    '空白':'pre-wrap','溢出换行':'anywhere',
})} }}

/* A document without frontmatter content leaves the box empty. */
{前缀}.frontmatter:empty{{ {样式({'显示':'none'})} }}

{前缀}.frontmatterSource{{ {样式({
    '外边距':0,'字体族':变量('ds-font-family-code'),'空白':'inherit',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'标记文本面板样式',
}]
