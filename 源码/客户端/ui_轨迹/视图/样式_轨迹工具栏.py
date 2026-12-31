'轨迹工具栏的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','所有样式']

样式模块='trajectory-toolbar'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root{{ {样式({
    '定位':'sticky','上':0,'层叠顺序':4,'盒模型':'border-box',
    '宽度':'100%','高度':变量('dsh-trajectory-toolbar-height'),
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '背景':变量('dsw-alias-bg-layer-1'),
})} }}

{前缀}.inner{{ {样式({
    '显示':'flex','交叉轴对齐':'center','盒模型':'border-box',
    '宽度':'100%','高度':'100%','内边距':f'0 6{像素}','间距':f'8{像素}',
})} }}

{前缀}.actions{{ {样式({
    '显示':'flex','弹性':'none','交叉轴对齐':'center','间距':f'2{像素}',
})} }}

{前缀}.toggle{{ {样式({
    '显示':'inline-flex','弹性':'none','交叉轴对齐':'center',
    '高度':f'20{像素}','内边距':f'0 7{像素}','间距':f'4{像素}',
    '边框':0,'边框圆角':变量('dsw-radius-sm'),
    '颜色':变量('dsw-alias-label-tertiary'),'背景':'transparent',
    '光标':'pointer','字体':变量('dsw-font-xxs-12'),
})} }}

{前缀}.toggle:hover{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.toggle[aria-pressed='true']{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.toggle:focus-visible{{ {样式({
    '轮廓':'1px solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'1{像素}',
})} }}

{前缀}.toggleIcon{{ {样式({
    '弹性':'none','宽度':f'12{像素}','高度':f'12{像素}',
    '描边':'currentColor','描边宽度':1.25,
    '描边线帽':'round','描边连接':'round',
})} }}

{前缀}.control{{ {样式({
    '显示':'inline-flex','弹性':'none','交叉轴对齐':'center','主轴对齐':'center',
    '盒模型':'border-box','宽度':f'88{像素}','高度':f'20{像素}',
    '内边距':f'0 5{像素}','间距':f'4{像素}','边框':0,'边框圆角':0,
    '颜色':变量('dsw-alias-label-tertiary'),'背景':'transparent',
    '光标':'pointer','字体':变量('dsw-font-xxs-12'),
})} }}

{前缀}.control[hidden]{{ {样式({'显示':'none'})} }}

{前缀}.control:hover:not(:disabled),{前缀}.control[aria-checked='true'],{前缀}.control[aria-pressed='true']{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.control:focus-visible{{ {样式({
    '轮廓':'1px solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'1{像素}',
})} }}

{前缀}.control:disabled{{ {样式({
    '颜色':变量('dsw-alias-label-dimmed'),'光标':'not-allowed',
})} }}

{前缀}.controlTrack{{ {样式({
    '定位':'relative','显示':'inline-block','弹性':'none',
    '宽度':f'20{像素}','高度':f'10{像素}','边框圆角':f'5{像素}',
    '背景':变量('dsw-alias-border-l2'),
    '过渡':f'background-color {120*毫秒} var(--ds-ease-in-out)',
})} }}

{前缀}.controlThumb{{ {样式({
    '定位':'absolute','上':f'2{像素}','左':f'2{像素}',
    '宽度':f'6{像素}','高度':f'6{像素}','边框圆角':'50%','角形状':'round',
    '背景':变量('dsw-alias-bg-layer-1'),
    '过渡':f'transform {120*毫秒} var(--ds-ease-in-out)',
})} }}

{前缀}.controlTrack[data-on='true']{{ {样式({
    '背景':变量('dsw-alias-state-business-primary'),
})} }}

{前缀}.controlTrack[data-on='true'] .controlThumb{{ {样式({
    '变换':f'translateX(10{像素})',
})} }}

{前缀}.action{{ {样式({
    '显示':'inline-flex','弹性':'none','交叉轴对齐':'center',
    '高度':f'20{像素}','内边距':f'0 5{像素}','间距':f'4{像素}',
    '边框':0,'边框圆角':变量('dsw-radius-sm'),
    '颜色':变量('dsw-alias-label-tertiary'),'背景':'transparent',
    '光标':'pointer','字体':变量('dsw-font-xxs-12'),
})} }}

{前缀}.action:hover{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.action:focus-visible{{ {样式({
    '轮廓':'1px solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'1{像素}',
})} }}

{前缀}.actionIcon{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
    '字体':'14px/14px var(--ds-font-family-code)',
})} }}

{前缀}.search{{ {样式({
    '显示':'flex','弹性':'0 1 164px','交叉轴对齐':'center',
    '最小宽度':f'84{像素}','高度':f'22{像素}','左外边距':'auto',
    '内边距':f'0 6{像素}','间距':f'4{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':变量('dsw-radius-sm'),
    '颜色':变量('dsw-alias-label-caption'),
    '背景':变量('dsw-alias-bg-layer-2'),
})} }}

{前缀}.search:hover{{ {样式({'边框颜色':变量('dsw-alias-label-caption')})} }}

{前缀}.search:focus-within{{ {样式({
    '边框颜色':变量('dsw-alias-state-business-primary'),
    '背景':变量('dsw-alias-bg-layer-1'),
})} }}

{前缀}.searchIcon{{ {样式({'弹性':'none'})} }}

{前缀}.searchInput{{ {样式({
    '最小宽度':'0','宽度':'100%','内边距':0,'边框':0,'轮廓':0,
    '颜色':变量('dsw-alias-label-primary'),'背景':'transparent',
    '字体':变量('dsw-font-xxs-12'),
})} }}

{前缀}.searchInput::placeholder{{ {样式({'颜色':变量('dsw-alias-label-caption')})} }}

{前缀}.searchInput::-webkit-search-cancel-button{{ {样式({
    '宽度':f'12{像素}','高度':f'12{像素}','光标':'pointer',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'轨迹工具栏样式',
}]
