'账号菜单的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='账号菜单'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root{{ {样式({'弹性':'1','最小宽度':'0'})} }}

{前缀}.anchor{{ {样式({'宽度':'100%'})} }}

{前缀}.trigger{{ {样式({
    '用户选择':'none','显示':'flex','交叉轴对齐':'center',
    '宽度':'100%','高度':f'44{像素}','间距':f'8{像素}','内边距':f'6{像素}',
    '边框':0,'边框圆角':变量('dsw-radius-md'),
    '背景':'transparent','颜色':变量('dsw-alias-label-primary'),
    '字体':'inherit','字号':f'14{像素}','光标':'pointer',
})} }}

{前缀}.trigger[data-collapsed='true']{{ {样式({
    '盒模型':'border-box','宽度':f'36{像素}','高度':f'36{像素}',
    '主轴对齐':'center','间距':0,'内边距':0,
})} }}

{前缀}.trigger:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.avatar{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'center','弹性':'none',
    '宽度':f'24{像素}','高度':f'24{像素}','边框圆角':'50%',
    '角形状':'round','背景':变量('dsw-alias-bg-skeleton'),
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.label{{ {样式({
    '溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
})} }}

/* 未登录启动行：32px 更多行，承载 14px 省略号 */
{前缀}.trigger[data-signed-out='true']:not([data-collapsed='true']){{ {样式({
    '高度':f'32{像素}','内边距':f'6{像素} 2{像素} 6{像素} 6{像素}','行高':f'20{像素}',
})} }}

{前缀}.signedOutMenu[role='menu']{{ {样式({
    '最小宽度':f'124{像素}','最大宽度':f'280{像素}','内边距':f'4{像素}',
})} }}

{前缀}.signedOutMenu [role='menuitem']{{ {样式({
    '最小高度':f'40{像素}','间距':f'8{像素}','内边距':f'8{像素} 10{像素}',
    '边框圆角':变量('dsw-radius-md'),
    '字号':f'14{像素}','行高':f'22{像素}',
})} }}

{前缀}.signedOutMenu [role='menuitem'] > span:first-child:not(:last-child){{ {样式({
    '宽度':f'16{像素}','高度':f'16{像素}',
    '颜色':变量('dsw-alias-menu-icon'),
})} }}

{前缀}.signedOutMenu [role='menuitem'] > span:first-child:not(:last-child) svg{{ {样式({
    '宽度':f'16{像素}','高度':f'16{像素}',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'账号菜单样式',
}]
