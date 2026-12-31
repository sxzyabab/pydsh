'加载指示器的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='document-loading'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.loading{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'12{像素}',
    '交叉轴对齐':'center','主轴对齐':'center','盒模型':'border-box',
    '宽度':'100%','高度':'100%','最小高度':0,'内边距':f'24{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
    '字体族':'var(--dsw-font, sans-serif)',
    '字号':'var(--dsh-content-font-size, 14px)',
    '行高':1.5,'文本对齐':'center','空白':'normal',
})} }}

{前缀}.inline{{ {样式({
    '显示':'inline-flex','弹性方向':'row','间距':f'8{像素}',
    '宽度':'auto','高度':'auto','内边距':0,'垂直对齐':'middle',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'文档加载指示器样式',
}]
