import type { UserPresets } from '@/types/presets';
import styles from "./UserPresetsTab.module.css"
import { MODIFIERS } from '@/constants/constants';

interface ModifiersProps {
  userPresets: UserPresets;
}

function formatModifier(m: string): string {
    return m
        .replaceAll("_", " ")
        .replace(/\b\w/g, (char) => char.toUpperCase());
}

function UserPresetsTab({ userPresets }: ModifiersProps) {
    const multipliers = userPresets?.multipliers;
    const modifiers = userPresets?.modifiers;
    if (!multipliers && !modifiers?.length) { return null; }

    return (
        <div className={styles["container"]}>
            <div className={styles["sections-row"]}>
                {multipliers && (
                    <section className={styles["section"]}>
                        <h3 className={styles["modifier-header"]}>Multipliers</h3>
                        <div className={styles["modifier-chip-container"]}>
                            {Object.entries(multipliers).map(([key, value]) => (
                                <span key={`${key}-${value}`} className="chip blue-chip">
                                    {formatModifier(key)}: {value}x
                                </span>
                            ))}
                        </div>
                    </section>
                )}

                {modifiers && (
                    <section className={styles["section"]}>
                        <h3 className={styles["modifier-header"]}>Modifiers</h3>
                        <div className={styles["modifier-chip-container"]}>
                            {modifiers.map((m, i) => (
                                <span
                                    key={`${m}-${i}`}
                                    className="chip blue-chip"
                                    title={MODIFIERS[m] || "Unknown modifier."}
                                >
                                    {formatModifier(m)}
                                </span>
                            ))}
                        </div>
                    </section>
                )}
            </div>
        </div>
    );
}

export default UserPresetsTab