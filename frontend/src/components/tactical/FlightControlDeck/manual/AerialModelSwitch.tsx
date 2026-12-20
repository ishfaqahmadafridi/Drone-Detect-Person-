import { AERIAL_MODEL_SWITCH, DRONE_MOVEMENT } from "@/constants/tactical";
import { useAerialModel } from "@/hooks/useAerialModel";
import type { AerialModelSwitchProps } from "@/types";

export function AerialModelSwitch({ following }: AerialModelSwitchProps) {
  const model = useAerialModel();
  if (!model.options.length && !model.error) return null;
  return (
    <section className={AERIAL_MODEL_SWITCH.panelClass} aria-label="Aerial detection model">
      <h3 className={DRONE_MOVEMENT.sectionLabelClass}>Aerial detection model</h3>
      <div className={AERIAL_MODEL_SWITCH.optionsClass}>
        {model.options.map(option => (
          <button key={option.id} className={`${DRONE_MOVEMENT.buttonClass} ${option.id === model.active ? AERIAL_MODEL_SWITCH.activeClass : ""}`}
            aria-pressed={option.id === model.active} disabled={model.pending || following || option.id === model.active}
            onClick={() => void model.select(option.id)}>
            {option.label}
          </button>
        ))}
      </div>
      {following && <p className={DRONE_MOVEMENT.mutedClass}>{AERIAL_MODEL_SWITCH.followingNote}</p>}
      {model.message && <p role="status" className={DRONE_MOVEMENT.messageClass}>{model.message}</p>}
      <p className={DRONE_MOVEMENT.mutedClass}>{AERIAL_MODEL_SWITCH.hint}</p>
      {model.error && <p role="alert" className={DRONE_MOVEMENT.errorClass}>{model.error}</p>}
    </section>
  );
}
