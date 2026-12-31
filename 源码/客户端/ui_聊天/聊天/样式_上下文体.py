'上下文体的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='context-body'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
/* Expanded context bodies: one code-block surface shared by every form */
{前缀}.text{{ {样式({
    '外边距':0,
    '颜色':变量('dsw-alias-label-secondary'),
    '字体':'inherit',
    '空白':'pre-wrap',
    '溢出换行':'anywhere',
})} }}

{前缀}.fields{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'2{像素}',
    '外边距':f'8{像素} 0 0','上内边距':f'8{像素}',
    '上边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
})} }}

{前缀}.field{{ {样式({
    '显示':'flex','间距':f'8{像素}','最小宽度':0,
})} }}

{前缀}.fieldKey{{ {样式({
    '弹性':'none','最小宽度':f'96{像素}',
    '颜色':变量('dsw-alias-label-caption'),
})} }}

{前缀}.fieldValue{{ {样式({
    '弹性':'1 1 auto','最小宽度':0,'外边距':0,
    '颜色':变量('dsw-alias-label-tertiary'),
    '溢出换行':'anywhere',
})} }}

{前缀}.files{{ {样式({
    '显示':'flex','弹性换行':'wrap','间距':f'4{像素} 12{像素}',
    '外边距':f'0 0 8{像素}','内边距':0,'列表样式':'none',
})} }}

{前缀}.file{{ {样式({
    '显示':'flex','交叉轴对齐':'baseline','间距':f'6{像素}','最小宽度':0,
})} }}

{前缀}.filePath{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
    '溢出换行':'anywhere',
})} }}

{前缀}.fileAction{{ {样式({
    '颜色':变量('dsw-alias-label-caption'),
})} }}

{前缀}.catalogNotice{{ {样式({
    '外边距':f'0 0 6{像素}',
    '颜色':变量('dsw-alias-label-caption'),
})} }}

{前缀}.entries{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'4{像素}',
    '外边距':0,'内边距':0,'列表样式':'none',
})} }}

{前缀}.entry{{ {样式({
    '显示':'flex','间距':f'8{像素}','最小宽度':0,
})} }}

{前缀}.entryName{{ {样式({
    '弹性':'none',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.entryDescription{{ {样式({
    '弹性':'1 1 auto','最小宽度':0,'溢出':'hidden',
    '颜色':变量('dsw-alias-label-tertiary'),
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.sections{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'8{像素}','外边距':0,
})} }}

{前缀}.section{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'2{像素}','最小宽度':0,
})} }}

{前缀}.sectionName{{ {样式({
    '颜色':变量('dsw-alias-label-caption'),
})} }}

{前缀}.sectionText{{ {样式({
    '外边距':0,
    '颜色':变量('dsw-alias-label-secondary'),
    '空白':'pre-wrap','溢出换行':'anywhere',
})} }}

{前缀}.relaySender{{ {样式({
    '外边距':f'0 0 6{像素}',
    '颜色':变量('dsw-alias-label-caption'),
    '溢出换行':'anywhere',
})} }}

{前缀}.recalls{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'2{像素}',
    '外边距':f'0 0 8{像素}','内边距':0,'列表样式':'none',
})} }}

{前缀}.recall{{ {样式({
    '显示':'flex','间距':f'8{像素}','最小宽度':0,
})} }}

{前缀}.recallLabel{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
    '溢出换行':'anywhere',
})} }}

{前缀}.recallCounts{{ {样式({
    '弹性':'none',
    '颜色':变量('dsw-alias-label-caption'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'ui-chat-context-body',
}]
