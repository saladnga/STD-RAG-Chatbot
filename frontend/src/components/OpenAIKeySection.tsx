import { useEffect, useState } from "react";
import { Select } from "antd";
import { setOpenaiKey, clearOpenaiKey, listOpenaiModels } from "../lib/api";
import { useNotify } from "../lib/notify";

// Saves immediately on its own action instead of riding the generic "Save changes" bar - the key is write-only, never echoed back (auth.py's _strip_openai_key).
export default function OpenAIKeySection({
  hasCustomKey,
  currentModel,
  onChange,
}: {
  hasCustomKey: boolean;
  currentModel: string | null;
  onChange: (hasCustomKey: boolean, model: string | null) => void;
}) {
  const notify = useNotify();
  const [input, setInput] = useState("");
  const [selectedModel, setSelectedModel] = useState(currentModel);
  const [models, setModels] = useState<string[]>([]); // what the saved key can use, from OpenAI
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (hasCustomKey) listOpenaiModels().then(setModels);
  }, [hasCustomKey]);

  // A new key always counts as a change; with a key already on file, just switching the model (without retyping the key) is also a valid save.
  const canSave =
    input.trim().length > 0 || (hasCustomKey && selectedModel !== currentModel);

  const save = async () => {
    if (!canSave) return;
    setSaving(true);
    try {
      const { ok, data } = await setOpenaiKey(
        input.trim() || undefined,
        selectedModel ?? undefined,
      );
      if (ok) {
        setInput("");
        setModels(data.models);
        setSelectedModel(data.openai_model);
        onChange(true, data.openai_model);
        notify.success("Saved - chat now uses this model.");
      } else {
        notify.error(data.detail || "Could not save that key");
      }
    } catch {
      notify.error("Connection error - please try again.");
    } finally {
      setSaving(false);
    }
  };

  const remove = () => {
    notify.confirm({
      title: "Remove your API key?",
      content: "Chat will go back to the app's default model.",
      danger: true,
      onOk: async () => {
        const { ok, data } = await clearOpenaiKey();
        if (ok) {
          setSelectedModel(null);
          setModels([]);
          onChange(false, null);
          notify.success("API key removed");
        } else {
          notify.error(data.detail || "Could not remove the key");
        }
      },
    });
  };

  return (
    <div className="border-b border-troy-line pb-6">
      <h3 className="text-lg font-medium text-troy-ink mb-1 font-mono">
        AI Model
      </h3>
      <p className="text-sm text-troy-ink/60 mb-4">
        {hasCustomKey
          ? "A personal OpenAI API key is on file - chat uses the model below, billed to your own OpenAI account."
          : "By default, chat uses the app's own key on its standard model. Add your own OpenAI API key to unlock a higher-tier model at your own cost."}
      </p>

      <div className="space-y-4">
        <div>
          <label className="field-label">
            OpenAI API Key
            {hasCustomKey && (
              <span className="normal-case tracking-normal ml-1">
                (leave blank to keep your current key)
              </span>
            )}
          </label>
          <input
            type="password"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="sk-..."
            className="field"
          />
        </div>

        {hasCustomKey && (
          <div>
            <label className="field-label">
              Model ({models.length} your key can use)
            </label>
            <Select
              size="large"
              showSearch
              className="w-full"
              value={selectedModel}
              loading={models.length === 0}
              options={models.map((m) => ({ value: m, label: m }))}
              onChange={setSelectedModel}
            />
          </div>
        )}

        <div className="pt-2 flex items-center justify-center gap-3">
          <button
            onClick={save}
            disabled={!canSave || saving}
            className="btn-primary"
          >
            {saving ? "Saving..." : "Apply Model Settings"}
          </button>
          {hasCustomKey && (
            <button
              onClick={remove}
              className="text-sm text-troy-ink/60 hover:text-troy-ink transition-colors"
            >
              Remove key
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
