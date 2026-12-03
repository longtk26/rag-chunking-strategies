"use client";

import { Suspense } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { BookOpenText, FlaskConical, GitCompareArrows, LayoutGrid, ListChecks, Scissors } from "lucide-react";
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
} from "@/components/ui/sidebar";
import { API_BASE_URL } from "@/lib/api-client";
import { ThemeToggle } from "./theme-toggle";

const NAV = [
  {
    label: "Results",
    items: [
      { href: "/", title: "Leaderboard", icon: LayoutGrid, exact: true },
      { href: "/runs", title: "Runs", icon: ListChecks },
      { href: "/compare", title: "Compare", icon: GitCompareArrows },
    ],
  },
  {
    label: "Build",
    items: [
      { href: "/runs/new", title: "New run", icon: FlaskConical, exact: true },
      { href: "/playground", title: "Chunk playground", icon: Scissors },
      { href: "/datasets", title: "Datasets", icon: BookOpenText },
    ],
  },
];

function NavLinks({ pathname }: { pathname: string | null }) {
  const isActive = (href: string, exact?: boolean) =>
    !!pathname && (exact ? pathname === href : pathname === href || (pathname.startsWith(`${href}/`) && pathname !== "/runs/new"));
  return (
    <>
      {NAV.map((group) => (
        <SidebarGroup key={group.label}>
          <SidebarGroupLabel>{group.label}</SidebarGroupLabel>
          <SidebarGroupContent>
            <SidebarMenu>
              {group.items.map((item) => (
                <SidebarMenuItem key={item.href}>
                  <SidebarMenuButton
                    isActive={isActive(item.href, item.exact)}
                    tooltip={item.title}
                    render={<Link href={item.href} />}
                  >
                    <item.icon />
                    <span>{item.title}</span>
                  </SidebarMenuButton>
                </SidebarMenuItem>
              ))}
            </SidebarMenu>
          </SidebarGroupContent>
        </SidebarGroup>
      ))}
    </>
  );
}

function ActiveNavLinks() {
  return <NavLinks pathname={usePathname()} />;
}

export function AppSidebar() {
  return (
    <Sidebar collapsible="icon">
      <SidebarHeader>
        <Link href="/" className="flex items-center gap-2 rounded-md px-2 py-1.5">
          <span className="flex size-7 shrink-0 items-center justify-center rounded-md bg-primary text-primary-foreground">
            <Scissors className="size-4" />
          </span>
          <span className="truncate text-sm leading-tight font-semibold group-data-[collapsible=icon]:hidden">
            Chunking Lab
            <span className="block text-xs font-normal text-muted-foreground">RAG evaluation</span>
          </span>
        </Link>
      </SidebarHeader>
      <SidebarContent>
        <Suspense fallback={<NavLinks pathname={null} />}>
          <ActiveNavLinks />
        </Suspense>
      </SidebarContent>
      <SidebarFooter>
        <div className="flex items-center justify-between gap-2 px-2 group-data-[collapsible=icon]:justify-center">
          <span className="truncate font-mono text-[11px] text-muted-foreground group-data-[collapsible=icon]:hidden" title={API_BASE_URL}>
            {API_BASE_URL.replace(/^https?:\/\//, "")}
          </span>
          <ThemeToggle />
        </div>
      </SidebarFooter>
    </Sidebar>
  );
}
