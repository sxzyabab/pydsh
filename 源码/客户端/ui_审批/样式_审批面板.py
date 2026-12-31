'审批面板的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='ApprovalPanel'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root{{ {样式({
    '显示':'flex','弹性方向':'column','交叉轴对齐':'center',
    '内边距':f'8{像素} calc(var(--dsh-composer-side-clearance) + 16{像素}) 12{像素}',
})} }}

{前缀}.card{{ {样式({
    '溢出':'hidden','宽度':'100%',
    '最大宽度':变量('dsh-chat-content-width'),
    '边框':f'1{像素} solid var(--dsw-alias-state-warn-secondary)',
    '边框圆角':变量('dsw-radius-xl'),
    '背景':变量('dsw-specific-input-major'),
    '盒阴影':变量('dsw-shadow-lv2'),
    变量('dsh-scrollbar-thumb'):'var(--dsw-alias-scrollbar-bg-l2)',
    变量('dsh-scrollbar-thumb-hover'):'var(--dsw-alias-scrollbar-hover-l2)',
})} }}

{前缀}.strip{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
    '内边距':f'10{像素} 16{像素}',
    '背景':变量('dsw-alias-state-warn-tertiary'),
    '颜色':变量('dsw-alias-state-warn-primary'),
    '字号':f'13{像素}','行高':f'18{像素}',
})} }}

{前缀}.body{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'6{像素}',
    '盒模型':'border-box',
    '最大高度':变量('dsh-composer-text-max-height'),
    '垂直溢出':'auto','内边距':f'12{像素} 16{像素} 0',
})} }}

{前缀}.headline{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
    '字号':f'15{像素}','字重':'500','行高':f'24{像素}',
})} }}

{前缀}.command{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
    '字体族':变量('ds-font-family-code'),
    '字号':f'13{像素}','行高':f'20{像素}','断词':'break-all',
})} }}

{前缀}.actionRow{{ {样式({
    '显示':'flex','主轴对齐':'flex-end','间距':f'8{像素}',
    '内边距':f'14{像素} 16{像素}',
})} }}

/* 拒绝按钮带的是按钮模块的样式标识，悬停配色只能从这个后代选择器补 */
{前缀} .reject:hover:not(:disabled){{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover-danger'),
    '颜色':变量('dsw-alias-state-error-primary'),
    '边框颜色':'transparent',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'审批面板样式',
}]
