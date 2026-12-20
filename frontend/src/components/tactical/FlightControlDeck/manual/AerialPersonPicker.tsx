import { DRONE_FOLLOW, DRONE_MOVEMENT } from "@/constants/tactical";
import { followOptionKey, isFollowable, personChipLabel } from "@/utils/droneFollow";
import type { AerialPersonPickerProps } from "@/types";

export function AerialPersonPicker({ people, selectedKey, disabled, emptyMessage, onPick }: AerialPersonPickerProps) {
  const top = people[0];
  const chosen = people.find(person => followOptionKey(person) === selectedKey);
  return (
    <div className={DRONE_FOLLOW.pickerClass} role="group" aria-label="People in aerial view">
      <span className={DRONE_MOVEMENT.sectionLabelClass}>People in aerial view</span>
      {people.length === 0 ? (
        <p className={DRONE_MOVEMENT.mutedClass}>{emptyMessage ?? DRONE_FOLLOW.pickerEmpty}</p>
      ) : (
        <>
          <div className={DRONE_FOLLOW.pickerChipsClass}>
            {people.map(person => {
              const key = followOptionKey(person);
              const active = key === selectedKey;
              return (
                <button key={key} type="button" aria-pressed={active} disabled={disabled || !isFollowable(person)}
                  title={isFollowable(person) ? undefined : DRONE_FOLLOW.pickerWeakHint}
                  className={`${DRONE_MOVEMENT.buttonClass} ${active ? DRONE_FOLLOW.activeClass : person === top ? DRONE_FOLLOW.pickerTopClass : ""} ${isFollowable(person) ? "" : DRONE_FOLLOW.pickerWeakClass}`}
                  onClick={() => onPick(key)}>
                  {personChipLabel(person)}
                </button>
              );
            })}
          </div>
          <p className={DRONE_MOVEMENT.mutedClass}>
            {DRONE_FOLLOW.pickerTopLabel}: {personChipLabel(top)} · {DRONE_FOLLOW.pickerSelectedLabel}: {chosen ? personChipLabel(chosen) : DRONE_FOLLOW.pickerNoneSelected}
          </p>
        </>
      )}
      <p className={DRONE_MOVEMENT.mutedClass}>{DRONE_FOLLOW.pickerHint}</p>
    </div>
  );
}
