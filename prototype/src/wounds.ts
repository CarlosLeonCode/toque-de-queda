/** The scratches that the father carries. There is no bar for them on screen:
 *  they show on his body and in how he moves. */
export class Wounds {
  /** Told after every change. */
  onChange: (count: number, before: number) => void = () => {};
  private amount = 0;

  get count(): number {
    return this.amount;
  }

  add(): void {
    this.set(this.amount + 1);
  }

  heal(many: number): void {
    this.set(this.amount - many);
  }

  set(count: number): void {
    const before = this.amount;
    this.amount = Math.max(0, count);
    if (this.amount !== before) this.onChange(this.amount, before);
  }
}
