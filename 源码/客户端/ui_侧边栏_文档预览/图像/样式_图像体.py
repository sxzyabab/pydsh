'图像体的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='image-body'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
/* The frame follows the scroller's width, so the image's percentage maximum
   resolves against the pane and never scrolls horizontally; a taller image
   grows the frame and scrolls vertically. */
{前缀}.frame{{ {样式({
    '显示':'flex','盒模型':'border-box',
    '宽度':'100%','最小宽度':'100%',
    '高度':'max-content','最小高度':'100%',
    '内边距':f'12{像素}',
    '字体族':'var(--dsw-font, sans-serif)','空白':'normal',
})} }}

{前缀}.frame:has([data-document-loading]){{ {样式({
    '高度':'100%',
})} }}

{前缀}.surface{{ {样式({
    '显示':'block','弹性':'none','最大宽度':'none','外边距':'auto',
})} }}

{前缀}.surface[hidden]{{ {样式({'显示':'none'})} }}

{前缀}.image{{ {样式({
    '显示':'block','宽度':'100%','最大宽度':'none',
    '高度':'auto','最大高度':'none',
    '边框圆角':变量('dsw-radius-md'),'用户选择':'none',
})} }}

{前缀}.status{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'center',
    '盒模型':'border-box','宽度':'100%','最小高度':'100%',
    '外边距':0,'内边距':f'10{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
    '字号':f'13{像素}','行高':1.5,'空白':'normal',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'图像体样式',
}]
