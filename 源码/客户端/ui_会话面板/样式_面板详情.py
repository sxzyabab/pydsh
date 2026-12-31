'会话面板悬停详情的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='session-panel-details'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.details{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'8{像素}','最小宽度':'0',
})} }}

{前缀}.title{{ {样式({
    '颜色':变量('dsw-alias-hovercard-label-primary'),
    '字号':f'14{像素}','行高':f'20{像素}','溢出换行':'anywhere',
})} }}

/* 长行最多六行；行本体视图才展示全文 */
{前缀}.line{{ {样式({
    '显示':'-webkit-box','溢出':'hidden',
    '颜色':变量('dsw-alias-hovercard-label-secondary'),
    '字号':f'12{像素}','行高':f'16{像素}','溢出换行':'anywhere',
    '-webkit-box-orient':'vertical','-webkit-line-clamp':6,'行数限制':6,
})} }}

{前缀}.status,{前缀}.facts{{ {样式({
    '显示':'flex','交叉轴对齐':'center',
    '颜色':变量('dsw-alias-hovercard-label-tertiary'),
    '字号':f'12{像素}','行高':f'20{像素}',
})} }}

{前缀}.status{{ {样式({'间距':f'8{像素}'})} }}

{前缀}.facts{{ {样式({
    '弹性换行':'wrap','间距':f'0 12{像素}','数字变体':'tabular-nums',
})} }}

{前缀}.fact{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'4{像素}','空白':'nowrap',
})} }}

{前缀}.factIcon{{ {样式({'显示':'inline-flex','弹性':'none'})} }}

{前缀}.factIcon svg{{ {样式({'宽度':f'14{像素}','高度':f'14{像素}'})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'会话面板详情样式',
}]
