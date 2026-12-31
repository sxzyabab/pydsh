'轨迹组头的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='trajectory-group-header'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root{{ {样式({
    '显示':'flex','交叉轴对齐':'center','盒模型':'border-box',
    '高度':f'36{像素}','内边距':f'0 20{像素}','间距':f'24{像素}','最小宽度':'0',
})} }}

{前缀}.title{{ {样式({
    '弹性':'none','字体':变量('dsw-font-xs-13'),
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.description{{ {样式({
    '弹性':'1 1 auto','最小宽度':'0','溢出':'hidden',
    '文本溢出':'ellipsis','空白':'nowrap',
    '字体':变量('dsw-font-xs-13'),
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'轨迹组头样式',
}]
