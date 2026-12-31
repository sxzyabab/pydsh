'侧边聊天的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式, css变量 as 变量, 像素

__all__=['样式模块', '前缀', '样式文本', '所有样式']

样式模块='sidechat'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
/* 页签正文铺满侧栏，滚动体自带背景，滚动条槽不着升起的表面 */
{前缀}.root{{ {样式({
    '显示':'flex','弹性方向':'column',
    '宽度':'100%','高度':'100%',
    '最小宽度':0,'最小高度':0,
    '背景':变量('dsw-alias-bg-base'),
    '隔离':'isolate',
})} }}

{前缀}.notice{{ {样式({
    '外边距':0,'内边距':f'12{像素} 16{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
    '字号':f'13{像素}','行高':f'20{像素}',
})} }}

{前缀}.titleIcon{{ {样式({
    '显示':'inline-flex','弹性收缩':0,
    '交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'16{像素}','高度':f'16{像素}',
})} }}

/* 引导卡片：整行可点，图标、标题与说明竖排 */
{前缀}.guideEntry{{ {样式({
    '显示':'flex','间距':f'14{像素}','交叉轴对齐':'center',
    '盒模型':'border-box','宽度':'100%','最小高度':f'56{像素}',
    '内边距':f'14{像素} 20{像素}',
    '颜色':变量('dsw-alias-label-primary'),'字体':'inherit',
    '文本对齐':'left','背景':变量('dsw-alias-bg-layer-1'),
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
    '边框圆角':变量('dsw-radius-xl'),
    '光标':'pointer',
})} }}

{前缀}.guideIcon{{ {样式({
    '显示':'flex','弹性收缩':0,'交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'26{像素}','高度':f'26{像素}',
})} }}

{前缀}.guideText{{ {样式({
    '显示':'flex','弹性增长':1,'弹性方向':'column',
    '间距':f'3{像素}','最小宽度':0,
})} }}

{前缀}.guideTitle{{ {样式({
    '溢出':'hidden','字号':f'14{像素}','行高':1.4,
    '空白':f'nowrap','文本溢出':'ellipsis',
})} }}

{前缀}.guideDescription{{ {样式({
    '溢出':'hidden','颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'11{像素}','行高':1.4,
    '空白':'nowrap','文本溢出':'ellipsis',
})} }}

/* 助手消息上的插入钮，与同排其它动作同尺寸 */
{前缀}.assistantAction{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'28{像素}','高度':f'28{像素}','内边距':f'6{像素}',
    '边框':'none','边框圆角':变量('dsw-radius-sm'),
    '背景':'transparent','颜色':变量('dsw-alias-label-tertiary'),
    '光标':'pointer',
})} }}

{前缀}.assistantAction:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

/* 会话面板里的分区：一行一场侧边会话 */
{前缀}.rows{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'2{像素}',
})} }}

{前缀}.row{{ {样式({
    '显示':'flex','间距':f'8{像素}','交叉轴对齐':'center',
    '宽度':'100%','内边距':f'5{像素} 6{像素}',
    '边框':'none','边框圆角':变量('dsw-radius-sm'),
    '背景':'transparent','颜色':变量('dsw-alias-label-primary'),
    '字体':'inherit','文本对齐':'left','光标':'pointer',
})} }}

{前缀}.row:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.rowTitle{{ {样式({
    '弹性增长':1,'最小宽度':0,'溢出':'hidden',
    '空白':'nowrap','文本溢出':'ellipsis','字号':f'13{像素}',
})} }}

{前缀}.rowTime{{ {样式({
    '弹性收缩':0,'颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'11{像素}',
})} }}

{前缀}.empty{{ {样式({
    '外边距':0,'颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'12{像素}',
})} }}

/* 对话框里的一行说明与一条错误 */
{前缀}.dialogStatus{{ {样式({
    '字号':f'12{像素}','行高':f'18{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.dialogError{{ {样式({
    '上外边距':f'8{像素}','字号':f'12{像素}','行高':f'18{像素}',
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.activityList{{ {样式({
    '外边距':f'0 0 8{像素}','左内边距':f'18{像素}',
    '字号':f'13{像素}','行高':f'20{像素}',
    '颜色':变量('dsw-alias-label-primary'),
    '溢出换行':'anywhere',
})} }}

{前缀}.dangerAction{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'侧边聊天样式',
}]
