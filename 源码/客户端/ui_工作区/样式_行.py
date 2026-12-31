'工作区行的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','所有样式']

样式模块='rows'
前缀=f'[data-dsh-css="{样式模块}"]'

#项目行、会话行与检索结果行共用
样式文本=f'''
{前缀}.projectRow,{前缀}.sessionRow{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'6{像素}',
    '边框圆角':变量('dsw-radius-md'),
    '内边距':f'0 {8*像素}',
    '行起始内边距':'calc(8px + var(--dsh-workspace-indent, 0px))',
    '光标':'pointer','用户选择':'none',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.projectRow:hover,{前缀}.sessionRow:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.sessionRow.selected{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.searchResultRow{{ {样式({
    '显示':'flex','弹性方向':'column','交叉轴对齐':'stretch',
    '宽度':'100%','最小高度':f'48{像素}','盒模型':'border-box',
    '边框':'none','边框圆角':变量('dsw-radius-lg'),
    '内边距':f'{4*像素} {8*像素}','背景':'transparent',
    '光标':'pointer','文本对齐':'left',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.searchResultRow:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.searchResultRow.selected{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.searchResultHeading{{ {样式({
    '显示':'flex','交叉轴对齐':'center','最小宽度':'0',
})} }}

{前缀}.searchResultTitle{{ {样式({
    '弹性':'0 1 auto','最小宽度':'0','左外边距':f'4{像素}',
    '溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
    '字号':f'14{像素}','行高':f'20{像素}',
})} }}

{前缀}.searchResultMeta{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'6{像素}',
    '最小宽度':'0','左外边距':f'20{像素}',
})} }}

{前缀}.searchResultWorkspace,{前缀}.searchResultSnippet{{ {样式({
    '溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
    '字号':f'12{像素}','行高':f'17{像素}',
})} }}

{前缀}.searchResultWorkspace{{ {样式({
    '弹性':'none','最大宽度':'40%',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.searchResultWorkspace:only-child{{ {样式({'最大宽度':'100%'})} }}

{前缀}.searchResultSnippet{{ {样式({
    '弹性':1,'最小宽度':'0',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.projectRow{{ {样式({
    '高度':f'34{像素}','交叉轴对齐':'center','盒模型':'border-box',
})} }}

{前缀}.projectRow .rowActions{{ {样式({'高度':f'20{像素}'})} }}

{前缀}.sessionRow{{ {样式({'高度':f'32{像素}','间距':0})} }}

{前缀}.sessionRow .title{{ {样式({'外边距':f'0 {6*像素} 0 {4*像素}'})} }}

{前缀}.slot{{ {样式({
    '弹性':'none','宽度':f'16{像素}','高度':f'20{像素}',
    '显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.visuallyHidden{{ {样式({
    '定位':'absolute','宽度':f'1{像素}','高度':f'1{像素}',
    '溢出':'hidden','裁剪':'rect(0 0 0 0)','空白':'nowrap',
})} }}

{前缀}.folderActive{{ {样式({
    '颜色':变量('dsw-alias-state-business-primary'),
})} }}

{前缀}.projectRow .chevron{{ {样式({'显示':'none'})} }}
{前缀}.projectRow:hover .chevron{{ {样式({'显示':'inline-flex'})} }}
{前缀}.projectRow:hover .folder{{ {样式({'显示':'none'})} }}

{前缀}.arrow{{ {样式({
    '过渡':f'transform {150*毫秒} var(--ds-ease-in-out)',
})} }}

{前缀}.arrowOpen{{ {样式({'变换':'rotate(90deg)'})} }}

{前缀}.projectText{{ {样式({
    '弹性':1,'最小宽度':'0','显示':'flex',
    '弹性方向':'column','间距':f'2{像素}',
})} }}

{前缀}.title{{ {样式({
    '最小宽度':'0','溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
    '字号':f'14{像素}','行高':f'20{像素}',
})} }}

{前缀}.renameInput{{ {样式({
    '最小宽度':'0','字号':f'14{像素}','行高':f'20{像素}',
    '内边距':f'0 {2*像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':变量('dsw-radius-sm'),
    '背景':变量('dsw-alias-button-elevated-fill'),
    '颜色':'inherit','轮廓':'none',
})} }}

{前缀}.sessionRow .title{{ {样式({'弹性':1})} }}

{前缀}.sessionRow .title[data-scrolled]{{ {样式({
    '遮罩图像':'linear-gradient(to right, transparent, #000 12px)',
})} }}

{前缀}.sessionRow .title[data-clipped]{{ {样式({
    '遮罩图像':'linear-gradient(to left, transparent, #000 12px)',
})} }}

{前缀}.sessionRow .title[data-scrolled][data-clipped]{{ {样式({
    '遮罩图像':'linear-gradient(to right, transparent, #000 12px, #000 calc(100% - 12px), transparent)',
})} }}

{前缀}.meta{{ {样式({
    '溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
    '字号':f'12{像素}','行高':f'20{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.time{{ {样式({
    '弹性':'none','字号':f'10{像素}','行高':f'16{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.pinIndicator{{ {样式({
    '显示':'inline-flex','弹性':'none',
    '宽度':f'16{像素}','高度':f'20{像素}',
    '交叉轴对齐':'center','主轴对齐':'center',
    '左外边距':f'6{像素}',
    '颜色':变量('dsw-alias-label-caption'),
})} }}

{前缀}.sessionRow.archived .title,{前缀}.searchResultRow.archived .searchResultTitle,{前缀}.searchResultRow.archived .searchResultWorkspace,{前缀}.searchResultRow.archived .searchResultSnippet{{ {样式({
    '颜色':变量('dsw-alias-label-caption'),
})} }}

{前缀}.dot{{ {样式({'弹性':'none'})} }}

{前缀}.rowActions{{ {样式({
    '弹性':'none','显示':'none','交叉轴对齐':'center','间距':f'15{像素}',
})} }}

{前缀}.projectRow:hover .rowActions,{前缀}.sessionRow:hover .rowActions,{前缀}.searchResultRow:hover .rowActions,{前缀}.projectRow.menuOpen .rowActions,{前缀}.sessionRow.menuOpen .rowActions{{ {样式({
    '显示':'inline-flex',
})} }}

{前缀}.searchResultHeading .rowActions{{ {样式({'左外边距':'auto'})} }}

{前缀}.sessionRow:hover .time,{前缀}.sessionRow.menuOpen .time{{ {样式({
    '显示':'none',
})} }}

{前缀}.sessionRow:hover .pinIndicator,{前缀}.sessionRow.menuOpen .pinIndicator{{ {样式({
    '显示':'none',
})} }}

@media (hover: hover){{
    {前缀}.sessionRow:hover .title,{前缀}.sessionRow.menuOpen .title{{ {样式({
        '文本溢出':'clip',
    })} }}
}}

{前缀}.projectRow.menuOpen,{前缀}.sessionRow.menuOpen{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.sessionRow.dropBefore,{前缀}.sessionRow.dropAfter{{ {样式({
    '定位':'relative',
})} }}

{前缀}.sessionRow.dropBefore::before,{前缀}.sessionRow.dropAfter::after{{ {样式({
    '内容':"''",'定位':'absolute','层叠顺序':1,
    '左':0,'右':f'4{像素}','高度':f'12{像素}',
    '背景':'''linear-gradient(
      55deg,
      transparent calc(50% - 1px),
      var(--dsw-alias-state-business-primary) calc(50% - 1px) calc(50% + 1px),
      transparent calc(50% + 1px)
    ) 0 0 / 5px 7px no-repeat,
    linear-gradient(
      125deg,
      transparent calc(50% - 1px),
      var(--dsw-alias-state-business-primary) calc(50% - 1px) calc(50% + 1px),
      transparent calc(50% + 1px)
    ) 0 5px / 5px 7px no-repeat,
    linear-gradient(
      var(--dsw-alias-state-business-primary) 0 0
    ) 4px 5px / calc(100% - 4px) 2px no-repeat''',
    '指针事件':'none',
})} }}

{前缀}.sessionRow.dropBefore::before{{ {样式({'上':f'-7{像素}'})} }}

{前缀}.sessionRow.dropAfter::after{{ {样式({'下':f'-7{像素}'})} }}

{前缀}.hoverContent{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'8{像素}',
})} }}

{前缀}.hoverTitle{{ {样式({
    '字号':f'14{像素}','行高':f'20{像素}','颜色':变量('dsw-alias-hovercard-label-primary'),
    '溢出换行':'break-word',
})} }}

{前缀}.hoverPath{{ {样式({
    '字号':f'12{像素}','行高':f'16{像素}','颜色':变量('dsw-alias-hovercard-label-secondary'),
    '断词':'break-all',
})} }}

{前缀}.hoverTime{{ {样式({
    '字号':f'12{像素}','行高':f'16{像素}','颜色':变量('dsw-alias-hovercard-label-secondary'),
})} }}

{前缀}.hoverStatus{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
    '字号':f'12{像素}','行高':f'20{像素}','颜色':变量('dsw-alias-hovercard-label-tertiary'),
})} }}

{前缀}.hoverArchived svg{{ {样式({
    '弹性收缩':0,'外边距':f'0 {-4*像素}',
})} }}

{前缀}.iconButton{{ {样式({
    '弹性':'none','显示':'inline-flex',
    '交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'16{像素}','高度':f'16{像素}',
    '边框':'none','边框圆角':变量('dsw-radius-xs'),
    '内边距':0,'背景':'transparent','光标':'pointer',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.iconButton:hover{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.chevron{{ {样式({
    '颜色':变量('dsw-alias-label-caption'),
})} }}

@media (prefers-reduced-motion: reduce){{
    {前缀}.arrow{{ {样式({'动画':'none','过渡':'none'})} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'工作区行样式',
}]
