'创建插件菜单项的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='create-plugin-menu-item'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.menuItem{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
    '宽度':'100%','内边距':f'8{像素} 10{像素}','边框':0,
    '边框圆角':变量('dsw-radius-sm'),
    '背景':'transparent','颜色':变量('dsw-alias-label-primary'),
    '文本对齐':'left','光标':'pointer','字体':'inherit',
})} }}

{前缀}.menuItem:hover:not(:disabled){{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.menuItem:focus-visible{{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'-1{像素}',
})} }}

{前缀}.menuItem:disabled{{ {样式({
    '不透明度':0.4,'光标':'default',
})} }}

{前缀}.copy{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'2{像素}',
    '最小宽度':'0','空白':'normal',
})} }}

{前缀}.description{{ {样式({
    '显示':'-webkit-box','最大高度':f'36{像素}',
    '溢出':'hidden','溢出换行':'anywhere',
    '颜色':变量('dsw-alias-label-secondary'),
    '字号':f'12{像素}','行高':f'18{像素}',
    '-webkit-box-orient':'vertical','-webkit-line-clamp':2,
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'创建插件菜单项样式',
}]
