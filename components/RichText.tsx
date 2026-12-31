'use client';

import { Placeholder } from '@tiptap/extensions';
import { EditorContent, useEditor, useEditorState, type Editor } from '@tiptap/react';
import StarterKit from '@tiptap/starter-kit';

type Tool = {
  label: string;
  icon: string;
  run: (editor: Editor) => void;
  /** The mark or block this turns on, if it can be on. */
  active?: [name: string, attributes?: Record<string, unknown>];
  enabled?: (editor: Editor) => boolean;
};

const TOOLS: Tool[] = [
  { label: 'Bold', icon: 'B', active: ['bold'], run: e => e.chain().focus().toggleBold().run() },
  { label: 'Italic', icon: 'I', active: ['italic'], run: e => e.chain().focus().toggleItalic().run() },
  { label: 'Underline', icon: 'U', active: ['underline'], run: e => e.chain().focus().toggleUnderline().run() },
  { label: 'Strikethrough', icon: 'S', active: ['strike'], run: e => e.chain().focus().toggleStrike().run() },
  { label: 'Heading', icon: 'H1', active: ['heading', { level: 2 }], run: e => e.chain().focus().toggleHeading({ level: 2 }).run() },
  { label: 'Small heading', icon: 'H2', active: ['heading', { level: 3 }], run: e => e.chain().focus().toggleHeading({ level: 3 }).run() },
  { label: 'Bulleted list', icon: '•', active: ['bulletList'], run: e => e.chain().focus().toggleBulletList().run() },
  { label: 'Numbered list', icon: '1.', active: ['orderedList'], run: e => e.chain().focus().toggleOrderedList().run() },
  { label: 'Quote', icon: '❝', active: ['blockquote'], run: e => e.chain().focus().toggleBlockquote().run() },
  { label: 'Undo', icon: '↶', enabled: e => e.can().undo(), run: e => e.chain().focus().undo().run() },
  { label: 'Redo', icon: '↷', enabled: e => e.can().redo(), run: e => e.chain().focus().redo().run() },
];

type Props = {
  label: string;
  placeholder: string;
  /** HTML to start with. Later changes to this are ignored. */
  initial: string;
  /** Gets HTML, or '' when nothing is written. */
  onChange: (html: string) => void;
};

export default function RichText({ label, placeholder, initial, onChange }: Props) {
  const editor = useEditor({
    extensions: [StarterKit.configure({ heading: { levels: [2, 3] } }), Placeholder.configure({ placeholder })],
    content: initial,
    textDirection: 'auto', // Each paragraph follows its own language.
    immediatelyRender: false,
    editorProps: { attributes: { class: 'diary-text', role: 'textbox', 'aria-multiline': 'true', 'aria-label': label } },
    onUpdate: ({ editor }) => onChange(editor.isEmpty ? '' : editor.getHTML()),
  });
  const tools = useEditorState({
    editor,
    selector: ({ editor }) => editor && TOOLS.map(({ active, enabled }) => ({
      on: active && editor.isActive(...active),
      off: enabled ? !enabled(editor) : false,
    })),
  });

  return (
    <div className="rich-text">
      <div className="rich-tools" role="toolbar" aria-label="Formatting">
        {TOOLS.map(({ label, icon, run, enabled }, index) => (
          <button key={label} type="button" aria-label={label} title={label} aria-pressed={tools?.[index].on} disabled={!editor || (tools ? tools[index].off : Boolean(enabled))}
            onMouseDown={event => event.preventDefault()} // Keep the selection.
            onClick={() => editor && run(editor)}>{icon}</button>
        ))}
      </div>
      <EditorContent editor={editor} />
    </div>
  );
}
