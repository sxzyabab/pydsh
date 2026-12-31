'账号分区的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='账号分区'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.section{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'16{像素}',
    '内边距':f'8{像素} 0','字号':f'13{像素}','行高':f'22{像素}',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.card,{前缀}.balanceCard{{ {样式({
    '内边距':f'12{像素} 16{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-settings-card-stroke)',
    '边框圆角':变量('dsw-radius-xl'),
    '背景':变量('dsw-alias-settings-card-fill'),
})} }}

{前缀}.card,{前缀}.row{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'space-between','间距':f'16{像素}',
})} }}

{前缀}.identity{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'10{像素}',
    '最小高度':f'44{像素}','最小宽度':'0',
})} }}

{前缀}.avatar{{ {样式({
    '弹性':'none','显示':'flex','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'32{像素}','高度':f'32{像素}','边框圆角':'50%',
    '角形状':'round','颜色':变量('dsw-alias-label-tertiary'),
    '背景':变量('dsw-alias-bg-skeleton'),
})} }}

{前缀}.identityCopy{{ {样式({
    '显示':'flex','弹性方向':'column','最小宽度':'0',
})} }}

{前缀}.name{{ {样式({'字号':f'14{像素}','字重':500})} }}

{前缀}.status,{前缀}.secondary,{前缀}.unavailable{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.balanceCard{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'8{像素}',
})} }}

{前缀}.row{{ {样式({
    '最小高度':f'40{像素}','内边距':f'6{像素} 0','盒模型':'border-box',
})} }}

{前缀}.divider{{ {样式({
    '上边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
})} }}

{前缀}.links,{前缀}.actions{{ {样式({
    '显示':'flex','主轴对齐':'flex-end','交叉轴对齐':'center',
    '间距':f'10{像素}','弹性换行':'wrap',
})} }}

{前缀}.linkButton{{ {样式({
    '弹性':'none','显示':'inline-flex','主轴对齐':'center','交叉轴对齐':'center',
    '盒模型':'border-box','高度':f'36{像素}','最小宽度':f'58{像素}',
    '内边距':f'0 14{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
    '边框圆角':变量('dsw-radius-md'),
    '字号':f'14{像素}','行高':f'22{像素}',
    '文本装饰':'none','空白':'nowrap',
    '颜色':变量('dsw-alias-label-primary'),'背景':'transparent',
})} }}

{前缀}.linkButton:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.linkButton:focus-visible{{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'2{像素}',
})} }}

{前缀}.unavailableLink{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
    '文本装饰':'underline','下划线偏移':f'3{像素}',
})} }}

{前缀}.unavailableLink:hover{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.unavailableLink:focus-visible{{ {样式({
    '轮廓':'2px solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'2{像素}','边框圆角':f'4{像素}',
})} }}

{前缀}.primary{{ {样式({
    '颜色':变量('dsw-alias-label-primary-foreground'),
    '背景':变量('dsw-alias-button-primary-fill'),
    '字重':500,'边框颜色':'transparent',
})} }}

{前缀}.primary:hover{{ {样式({
    '背景':变量('dsw-alias-button-primary-hover'),
})} }}

{前缀}.signedOut{{ {样式({
    '显示':'flex','弹性方向':'column','交叉轴对齐':'center','主轴对齐':'center',
    '最小高度':'calc(100% + 16px)','下外边距':f'-16{像素}',
    '下内边距':f'8{像素}','盒模型':'border-box',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.signedOutContent{{ {样式({
    '显示':'flex','弹性方向':'column','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':'100%','最小高度':f'60{像素}','内边距':f'12{像素} 0','间距':f'20{像素}',
})} }}

{前缀}.signedOutCopy{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'4{像素}',
    '宽度':'100%','文本对齐':'center',
})} }}

{前缀}.signedOutTitle{{ {样式({
    '字号':f'14{像素}','行高':f'22{像素}',
})} }}

{前缀}.signedOutDescription{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'12{像素}','行高':f'18{像素}',
})} }}

{前缀}.signInButton{{ {样式({
    '最小宽度':f'72{像素}','字重':500,
})} }}

{前缀}.amount{{ {样式({
    '显示':'flex','弹性换行':'wrap','主轴对齐':'flex-end',
    '字号':f'18{像素}','行高':f'28{像素}','字重':510,
})} }}

{前缀}.amount > span + span::before{{ {样式({
    '内容':"' + '",'空白':'pre',
})} }}

{前缀}.accountInfo{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'2{像素}','弹性':'none',
    '颜色':变量('dsw-alias-label-primary'),
    '字号':f'13{像素}','行高':f'22{像素}','文本装饰':'none',
})} }}

{前缀}.bonusValue{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'flex-end','间距':f'8{像素}',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'账号分区样式',
}]
