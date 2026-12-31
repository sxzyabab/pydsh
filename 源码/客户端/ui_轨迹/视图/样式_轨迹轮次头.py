'轨迹轮次头的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='trajectory-turn-header'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root{{ {样式({
    '定位':'sticky','上':0,'层叠顺序':1,'盒模型':'border-box',
    '宽度':'100%','高度':f'44{像素}',
    '背景':变量('dsw-alias-button-ghost-active-fill'),
})} }}

{前缀}.inner{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'space-between',
    '盒模型':'border-box','宽度':'100%','最大宽度':f'880{像素}',
    '高度':'100%','外边距':'0 auto','内边距':f'0 16{像素}',
})} }}

{前缀}.title{{ {样式({
    '弹性':'none','字体':变量('dsw-font-xs-strong-13'),
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.columns{{ {样式({
    '弹性':'none','显示':'flex','交叉轴对齐':'center',
    '宽度':f'320{像素}','间距':f'12{像素}',
    '右外边距':f'8{像素}',
})} }}

{前缀}.column{{ {样式({
    '弹性':'none','宽度':f'71{像素}','文本对齐':'left',
    '字体':变量('dsw-font-xs-13'),
    '颜色':变量('dsw-alias-label-secondary'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'轨迹轮次头样式',
}]
