'会话日程标记与悬停任务的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='session-schedule-mark'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.mark{{ {样式({
    '弹性':'none','显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'16{像素}','高度':f'20{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.tasks{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'8{像素}',
    变量('dsh-schedule-hover-ink'):'var(--dsw-static-neutral-00, #ffffff)',
    变量('dsh-schedule-hover-muted'):'var(--dsw-static-neutral-300, #cfd3d6)',
    变量('dsh-schedule-hover-dim'):'var(--dsw-static-neutral-400, #adb2b8)',
})} }}

{前缀}.task{{ {样式({
    '显示':'flex','交叉轴对齐':'flex-start','间距':f'8{像素}','最小宽度':'0',
})} }}

{前缀}.taskIcon{{ {样式({
    '弹性':'none','显示':'inline-flex','交叉轴对齐':'center',
    '高度':f'16{像素}','颜色':'var(--dsh-schedule-hover-muted)',
})} }}

{前缀}.taskBody{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'2{像素}','最小宽度':'0',
})} }}

{前缀}.taskName{{ {样式({
    '字号':f'12{像素}','行高':f'16{像素}',
    '颜色':'var(--dsh-schedule-hover-ink)','溢出换行':'break-word',
})} }}

{前缀}.taskTiming{{ {样式({
    '字号':f'12{像素}','行高':f'16{像素}',
    '颜色':'var(--dsh-schedule-hover-muted)',
})} }}

{前缀}.taskRelative{{ {样式({
    '颜色':'var(--dsh-schedule-hover-dim)','溢出换行':'anywhere',
})} }}

{前缀}.omitted{{ {样式({
    '字号':f'12{像素}','行高':f'16{像素}',
    '颜色':'var(--dsh-schedule-hover-dim)',
})} }}

{前缀}.visuallyHidden{{ {样式({
    '定位':'absolute','宽度':f'1{像素}','高度':f'1{像素}',
    '溢出':'hidden','裁剪':'rect(0 0 0 0)','空白':'nowrap',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'日程会话标记样式',
}]
