import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { OrbitArtwork } from "./OrbitArtwork";

// NEXT-V183: the wheel stands still for readers who ask for reduced motion, and costs nothing unseen.
function motionPreference(reduced: boolean) {
  const state = { matches: reduced, change: () => undefined as void };
  vi.stubGlobal("matchMedia", () => ({ get matches() { return state.matches; }, addEventListener: (_: string, listener: () => void) => { state.change = listener; }, removeEventListener: () => undefined }));
  return (next: boolean) => act(() => { state.matches = next; state.change(); });
}
const wheel = () => document.querySelector(".orbit-art") as HTMLElement;
const playState = () => (document.querySelector(".orbit-auto") as HTMLElement).style.animationPlayState;

afterEach(() => { cleanup(); vi.unstubAllGlobals(); vi.restoreAllMocks(); });

describe("the zodiac wheel", () => {
  it("is a still picture with no controls under reduced motion", () => {
    motionPreference(true);
    render(<OrbitArtwork />);
    expect(screen.getByRole("img", { name: "Decorative zodiac wheel" })).toBe(wheel());
    expect(wheel().querySelectorAll("svg text")).toHaveLength(12);
    expect(document.querySelector(".orbit-auto")).toBeNull();
    expect(screen.queryAllByRole("button")).toHaveLength(0);
    expect(wheel()).not.toHaveAttribute("tabindex");
  });

  it("follows a change of the preference while the page is open, even in the middle of a drag", () => {
    const prefer = motionPreference(false);
    render(<OrbitArtwork />);
    expect(playState()).toBe("running");
    fireEvent.pointerDown(wheel(), { pointerId: 1, button: 0 });
    prefer(true);
    expect(document.querySelector(".orbit-auto")).toBeNull();
    expect(screen.queryAllByRole("button")).toHaveLength(0);
    prefer(false);
    expect(playState()).toBe("running");
    expect(screen.getAllByRole("button")).toHaveLength(4);
  });

  it("pauses off-screen and in a hidden tab, and goes on when seen again", () => {
    motionPreference(false);
    let seen: (entries: { isIntersecting: boolean }[]) => void = () => undefined;
    const disconnect = vi.fn();
    vi.stubGlobal("IntersectionObserver", class { constructor(callback: typeof seen) { seen = callback; } observe() { /* the test calls back */ } disconnect = disconnect; });
    const hidden = vi.spyOn(document, "hidden", "get").mockReturnValue(false);
    const { unmount } = render(<OrbitArtwork />);
    expect(playState()).toBe("running");
    act(() => seen([{ isIntersecting: false }]));
    expect(playState()).toBe("paused");
    act(() => seen([{ isIntersecting: true }]));
    expect(playState()).toBe("running");
    hidden.mockReturnValue(true); fireEvent(document, new Event("visibilitychange"));
    expect(playState()).toBe("paused");
    // The reader's own choice is untouched: the button still offers "Pause".
    expect(screen.getByRole("button", { name: "Pause automatic wheel rotation" })).toBeInTheDocument();
    hidden.mockReturnValue(false); fireEvent(document, new Event("visibilitychange"));
    expect(playState()).toBe("running");
    unmount();
    expect(disconnect).toHaveBeenCalled();
  });
});
